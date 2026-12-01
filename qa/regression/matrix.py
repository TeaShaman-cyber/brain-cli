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
    allowed_log=('ROW ','EDIT_GRAPH_PARITY=','PERMUTATION_CASES=','STATE_CASES=','CONFIG_CONTROL ','FAILURE_MATRIX_CASES=','transport read error=','ERROR_PRECEDENCE PASS')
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
    for name in ('TestResearchRetryDateMargin','TestResearchBackoffLoopBounds','TestResearchGeneratedBackoff'):
        app[name]='SATURATED_HTTP_DATE_BYPASSES_BUDGET_CHECK' if name=='TestResearchRetryDateMargin' else None
    app['TestResearchGeneratedBackoff/9223372036754775807']=None
    app['TestResearchGeneratedBackoff/9223372036754775808']='INFEASIBLE_BACKOFF_ADMITTED'
    for name in ('TestResearchDurationBoundary','TestResearchCacheTTLBoundary','TestResearchGeneratedVersion','TestResearchOversizedHTTPStatus','TestResearchInputLimitBoundary','TestResearchBoundedDecideUpdate','TestResearchUpdateReadError','TestResearchOutputMatrix','TestResearchHumanBytesBounds'):
        cmd[name]=None
    for kind,values,bad,marker in (
        ('timeout',('5','9223372036','9223372037'),'9223372037','POSITIVE_TIMEOUT_WRAPPED'),
        ('retry-after',('9223372036','9223372037'),'9223372037','RETRY_AFTER_BUDGET_NOT_HONORED')):
        for value in values:cmd['TestResearchDurationBoundary/'+kind+'-'+value]=marker if value==bad else None
    add('TestResearchCacheTTLBoundary',['60','9223372036','9223372037'],['9223372037'],'POSITIVE_TTL_EXPIRED_IMMEDIATELY')
    add('TestResearchGeneratedVersion',['v9223372036854775807.0.0','v9223372036854775808.0.0'],['v9223372036854775808.0.0'],'NEWER_NUMERIC_VERSION_MISORDERED')
    statuses=['/'.join(x) for x in itertools.product(('models','decide'),('401','429'),('false','true'))]
    add('TestResearchOversizedHTTPStatus',statuses,[x for x in statuses if x.endswith('/true')],'STATUS_LOST')
    for mode in ('ask','compare','council','decide','draw','ask-file'):
        cmd['TestResearchInputLimitBoundary/'+mode]=None
        add('TestResearchInputLimitBoundary/'+mode,['4096','9223372036854775806','9223372036854775807'],[],None)
    for mode in ('decide','update'):
        cmd['TestResearchBoundedDecideUpdate/'+mode]=None
        add('TestResearchBoundedDecideUpdate/'+mode,['small','exact','oversized'],[],None)
    add('TestResearchUpdateReadError',['truncated=false','truncated=true'],[],None)
    modes=('ask-text','ask-json','ask-stream','ask-dry','compare-text','compare-json','compare-dry','council-text','council-json','council-dry','decide-text','decide-json','decide-dry','draw-path','draw-json','draw-dry','models-text','models-json','ping-text','ping-json','config-path','config-get','config-list','update-check')
    for mode in modes:
        cmd['TestResearchOutputMatrix/'+mode]=None
        add('TestResearchOutputMatrix/'+mode,['normal','zero','partial'],[],None)
    add('TestResearchOutputMatrix',['stderr-control','error-precedence'],[],None)
    return {'internal/app':app,'cmd':cmd}

def classify_resource(name, raw, rc):
    if name=='bounded_response':
        rows=[json.loads(line) for line in raw.splitlines()]
        expected={(c,m) for c in ('models','draw') for m in ('small','large')}
        ids=[(r['command'],r['mode']) for r in rows]
        if len(ids)!=len(expected) or set(ids)!=expected:raise ValueError('resource census mismatch')
        if rc!=int(any(r['mode']=='large' and r['exit']==0 for r in rows)):
            raise ValueError('resource fixture exit mismatch')
        return {'/'.join(k):'PASS' if row['exit']==(0 if k[1]=='small' else 5) else 'REGRESSION' for k,row in zip(ids,rows)}
    if name=='stdout_failure':
        lines=raw.splitlines()
        rows=[re.fullmatch(r'(--dry-run|--json|text): control=(\d+) ENOSPC=(\d+) stderr=.*',line) for line in lines[:-1]]
        if len(rows)!=3 or not all(rows) or {r[1] for r in rows}!={'--dry-run','--json','text'}:
            raise ValueError('stdout census mismatch')
        if any(r[2]!='0' for r in rows):raise ValueError('stdout control failure')
        bad=sum(r[3]=='0' for r in rows)
        if lines[-1]!=f'requests=4 false_successes={bad}' or rc!=int(bool(bad)):
            raise ValueError('stdout fixture exit/count mismatch')
        return {r[1]:'PASS' if r[3]=='1' else 'REGRESSION' for r in rows}
    raise ValueError('unknown resource fixture')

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
            'multimodel_failures_test.go.txt':'cmd/research_multimodel_test.go',
            'duration_boundary_test.go.txt':'cmd/research_duration_boundary_test.go',
            'cache_ttl_boundary_test.go.txt':'cmd/research_cache_ttl_boundary_test.go',
            'oversized_status_test.go.txt':'cmd/research_oversized_status_test.go',
            'input_limit_boundary_test.go.txt':'cmd/research_input_limit_boundary_test.go',
            'bounded_decide_update_test.go.txt':'cmd/research_bounded_decide_update_test.go',
            'update_read_error_test.go.txt':'cmd/research_update_read_error_test.go',
            'output_matrix_test.go.txt':'cmd/research_output_matrix_test.go',
            'retry_date_margin_test.go.txt':'internal/app/research_retry_date_test.go',
            'backoff_loop_bounds_test.go.txt':'internal/app/research_backoff_loop_test.go',
            'human_bytes_bounds_test.go.txt':'cmd/research_human_bytes_test.go',
            'backoff_boundary_test.go.in':'internal/app/research_backoff_boundary_test.go',
            'version_boundary_test.go.in':'cmd/research_version_boundary_test.go'
        }.items():
            target=source/dst
            if target.exists():raise ValueError('fixture collision '+dst)
            adapted=ROOT/'qa/regression/fixtures'/f
            template=adapted if adapted.is_file() else FIX/f
            if f.endswith('.in'):
                low,high=('9223372036754775807','9223372036754775808') if f.startswith('backoff') else ('9223372036854775807','9223372036854775808')
                target.write_text(template.read_text().replace('@SAFE@',low).replace('@UNSAFE@',high))
            else:shutil.copyfile(template,target)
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
            for fixture in ('stdout_failure','bounded_response'):
                try:
                    log=output/(fixture+'.log')
                    rc=run_logged([sys.executable,'-B',str(FIX/(fixture+'.py')),str(binary)],source,log,180)
                    classified=classify_resource(fixture,log.read_text(),rc)
                    results.update({fixture+'/'+k:v for k,v in classified.items()})
                except (ValueError,OSError,subprocess.TimeoutExpired,KeyError,IndexError) as e:
                    results[fixture+'/harness']='ERROR'
                    (output/(fixture+'.error')).write_text(str(e))
    summary=dict(provenance=provenance,counts=dict(collections.Counter(results.values())),results=results,exit=disposition(results))
    (output/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='results'},sort_keys=True))
    return summary['exit']

if __name__=='__main__':sys.exit(main())
