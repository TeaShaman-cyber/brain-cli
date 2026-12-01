"""Replay practical Brain CLI tests. No network except test loopback / Go dependencies."""
import argparse
import collections
import itertools
import json
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
FIX=ROOT/'qa/codegraph/fixtures'
EVIDENCE=ROOT/'qa/codegraph/evidence'

def disposition(results):
    if not results or set(results.values())-{'PASS','FIXED','KNOWN_FAIL','REGRESSION'}:return 2
    return int('REGRESSION' in results.values())

def classify_go(events, rc, expected):
    runs=collections.Counter()
    ends=collections.defaultdict(list)
    diagnostics=collections.defaultdict(list)
    allowed_log=('ROW ','EDIT_GRAPH_PARITY=','PERMUTATION_CASES=','STATE_CASES=','CONFIG_CONTROL ','FAILURE_MATRIX_CASES=')
    for e in events:
        a,t=e['Action'],e.get('Test','')
        if a=='run':runs[t]+=1
        if a in ('pass','fail','skip'):ends[t].append(a)
        if a=='output':
            line=e.get('Output','')
            if re.search(r'WARNING: DATA RACE|panic:|fatal error:|\[build failed\]',line):
                raise ValueError('unsafe Go output: '+line)
            for msg in re.findall(r'^\s*[^\n]*?\.go:\d+: (.*)$',line,re.M):
                if not msg.startswith(allowed_log):diagnostics[t].append(msg)
    if runs!=collections.Counter(expected.keys()) or set(ends)!=set(expected)|{''}:
        raise ValueError('Go census mismatch')
    if any(len(v)!=1 or v[0]=='skip' for v in ends.values()):
        raise ValueError('missing/duplicate/skipped terminal')
    leaves={t for t in expected if not any(x.startswith(t+'/') for x in expected)}
    parents=set(expected)-leaves
    results={}
    for t in leaves:
        marker=expected[t]
        if ends[t]==['pass']:
            results[t]='FIXED' if marker else 'PASS'
            if diagnostics[t]:raise ValueError('passing test has unexpected diagnostics '+t)
        else:
            results[t]='KNOWN_FAIL' if marker and diagnostics[t]==[marker] else 'REGRESSION'
    for t in parents|{''}:
        failed=any(ends[x]==['fail'] for x in leaves if not t or x.startswith(t+'/'))
        if diagnostics[t] or ends[t]!=['fail' if failed else 'pass']:
            raise ValueError('unexpected parent/package failure: '+t)
    if rc!=int(ends['']==['fail']):raise ValueError('Go exit mismatch')
    return results

def classify_rows(rows, expected, keys, warnings):
    ids=[tuple(r[k] for k in keys) for r in rows]
    if collections.Counter(ids)!=collections.Counter(expected) or len(set(ids))!=len(ids):
        raise ValueError('JSONL census mismatch')
    results={}
    for key,row in zip(ids,rows):
        if key in warnings:
            actual=row['warning']
            if type(actual) is not bool:raise ValueError('invalid warning value')
            results[str(key)]=('PASS' if warnings[key] else 'FIXED') if actual else ('REGRESSION' if warnings[key] else 'KNOWN_FAIL')
        else:results[str(key)]='PASS'
    return results

def go_plan():
    app={'TestResearchEditGraph':None,'TestResearchPrefixPriority':None,
         'TestResearchPrefixPriority/cache-order':'PREFIX_PRIORITY_LOST',
         'TestResearchPrefixPriority/aliases-before-cache':'PREFIX_PRIORITY_LOST'}
    cmd={x:None for x in ('TestResearchPrefixPriorityCLI','TestResearchCouncilPermutation','TestResearchCouncilRotateBoundary','TestResearchCouncilBlindError','TestResearchCouncilStateModel','TestResearchJSONErrorEnvelope','TestResearchMultiModelFailureMatrix','TestResearchBlindMetadata')}
    def add(parent,children,failed,marker):
        for x in children:cmd[parent+'/'+x]=marker if x in failed else None
    add('TestResearchPrefixPriorityCLI',['4','5'],['5'],'PREFIX_SUGGESTION_OMITTED')
    add('TestResearchCouncilRotateBoundary',list('2345'),['2'],'ROTATE_BACK_TO_BACK')
    add('TestResearchCouncilBlindError',['false','true'],['true'],'BLIND_DIAGNOSTIC_IDENTITY')
    options=[v+o for v,o in itertools.product(('ask','compare','council'),('--max-output-tokens=-1','--extra-body=not-json'))]+['--rounds=0','--order=invalid']
    add('TestResearchJSONErrorEnvelope',options,options,'JSON_ENVELOPE_MISSING')
    blind=['/'.join(x) for x in itertools.product(('compare','council'),('success','mixed-named','all-generic'),('false','true'))]
    add('TestResearchBlindMetadata',blind,['compare/mixed-named/true','compare/all-generic/true','council/mixed-named/true'],'BLIND_JSON_IDENTITY')
    return {'internal/app':app,'cmd':cmd}

def python_plan():
    return [
      ('interrupt_custody','interrupt-44',('verb','phase','signal','mode'),18),
      ('mixed_custody','mixed-45',('verb','mode','scenario','signal','blind','permissive'),17),
      ('retry_custody','retry-46',('verb','mode','prefix','failure','retries','recover','quiet','permissive'),126)]

def read_jsonl(path):
    return [json.loads(x) for x in path.read_text().splitlines()]

BASELINE_SHA256={
    'interrupt-44':'7a221f0a68f9d695c95859e1280a8af4c887e2e04f56a86ea543204eff453683',
    'mixed-45':'346e3297c14e3fbe618c17d69a6d570941e8908f1ff9b2bf95fb8fd8dc6c37e6',
    'retry-46':'c797ab1652aca1ff9fe91d64d8b47651974dcc25fc97e0aa9ca97ff5468e3b29',
}

def verified_jsonl(path,digest):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('baseline hash mismatch: '+str(path))
    return [json.loads(x) for x in raw.decode().splitlines()]

def run_logged(args,cwd,log,timeout):
    with log.open('wb') as out,log.with_suffix(log.suffix+'.stderr').open('wb') as err:
        return subprocess.run(args,cwd=cwd,stdout=out,stderr=err,timeout=timeout,check=False).returncode

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source_repo',type=Path)
    p.add_argument('revision')
    p.add_argument('output',type=Path)
    a=p.parse_args()
    output=a.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    repo=a.source_repo.resolve()
    sha=subprocess.check_output(['git','-C',str(repo),'rev-parse','--verify','--end-of-options',a.revision+'^{commit}'],text=True).strip()
    results={}
    provenance={'source_commit':sha,'baseline_sha256':BASELINE_SHA256}
    with tempfile.TemporaryDirectory(prefix='brain-regression-') as td:
        tmp=Path(td);source=tmp/'source';source.mkdir()
        # Git archive avoids leaving registered worktrees on errors.
        archive=tmp/'source.tar'
        subprocess.run(['git','-C',str(repo),'archive','--format=tar','-o',str(archive),sha],check=True)
        subprocess.run(['tar','-xf',str(archive),'-C',str(source)],check=True)
        archive.unlink()
        provenance['go_version']=subprocess.check_output(['go','version'],cwd=source,text=True).strip()
        for f,dst in {
            'suggest_oracle_test.go.txt':'internal/app/research_suggest_test.go',
            'suggest_cli_test.go.txt':'cmd/research_suggest_cli_test.go',
            'council_contracts_test.go.txt':'cmd/research_council_contracts_test.go',
            'council_state_test.go.txt':'cmd/research_council_state_test.go',
            'multimodel_failures_test.go.txt':'cmd/research_multimodel_test.go'
        }.items():
            target=source/dst
            if target.exists():raise ValueError('fixture collision '+dst)
            shutil.copyfile(FIX/f,target)
        for pkg,expected in go_plan().items():
            name=pkg.replace('/','-')
            try:
                names='^('+'|'.join(t for t in expected if '/' not in t)+')$'
                log=output/(name+'.jsonl')
                rc=run_logged(['go','test','-mod=readonly','-json','-race','-count=1','-run',names,'./'+pkg],source,log,180)
                classified=classify_go(read_jsonl(log),rc,expected)
                results.update({name+'/'+k:v for k,v in classified.items()})
            except (ValueError,OSError,subprocess.TimeoutExpired,KeyError) as e:
                results[name+'/harness']='ERROR'
                (output/(name+'.error')).write_text(str(e))
        binary=tmp/'brain'
        rc=run_logged(['go','build','-mod=readonly','-o',str(binary),'.'],source,output/'build.log',120)
        if rc:results['build']='ERROR'
        else:
            for fixture,ev,keys,count in python_plan():
                try:
                    old=verified_jsonl(EVIDENCE/ev/'results.jsonl',BASELINE_SHA256[ev])
                    expected=[tuple(r[k] for k in keys) for r in old]
                    if len(expected)!=count:raise ValueError('historical census mismatch')
                    warnings={tuple(r[k] for k in keys):r['warning'] for r in old if r.get('permissive')}
                    log=output/(fixture+'.jsonl')
                    rc=run_logged([sys.executable,'-B',str(FIX/(fixture+'.py')),str(binary)],source,log,180)
                    if rc:raise ValueError('fixture nonzero '+str(rc))
                    classified=classify_rows(read_jsonl(log),expected,keys,warnings)
                    results.update({fixture+'/'+k:v for k,v in classified.items()})
                except (ValueError,OSError,subprocess.TimeoutExpired,KeyError) as e:
                    results[fixture+'/harness']='ERROR'
                    (output/(fixture+'.error')).write_text(str(e))
    summary=dict(provenance=provenance,counts=dict(collections.Counter(results.values())),results=results,exit=disposition(results))
    (output/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},sort_keys=True))
    return summary['exit']

if __name__=='__main__':sys.exit(main())
