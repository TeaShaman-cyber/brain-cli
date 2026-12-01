"""Read-only revision watch; the research baseline is never rewritten."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

QA='49cf944a0575db4071742ac9bb894198c3030dba'
BASELINE='qa/codegraph/evidence/boundary-48/replay/summary.json'
WORKFLOW='.github/workflows/upstream-watch.yml'
ARTIFACT='brain-upstream-watch-receipt'
UPSTREAM='https://github.com/icheer/brain-cli.git'

def validate(r, base):
    if not isinstance(r,dict):raise ValueError('receipt type')
    for field,n in (('source',40),('qa',40),('key',64)):
        if not re.fullmatch('[0-9a-f]{%d}'%n,r[field]):raise ValueError('invalid '+field)
    m=r['matrix']; results=m['results']
    if m['provenance']['source_commit']!=r['source'] or set(results)!=set(base):
        raise ValueError('source/census mismatch')
    for name,value in results.items():
        allowed={'PASS','REGRESSION'} if base[name]=='PASS' else {'KNOWN_FAIL','FIXED','REGRESSION'}
        if value not in allowed:raise ValueError('invalid status '+name)
    if dict(Counter(results.values()))!=m['counts'] or m['exit']!=int('REGRESSION' in results.values()):
        raise ValueError('counts/exit mismatch')
    return m['exit']==0

def reusable(r,source,qa,key,base):
    try:
        return validate(r,base) and (r['source'],r['qa'],r['key'])==(source,qa,key)
    except (KeyError,ValueError,TypeError):return False

def compare(current,previous,base):
    validate(current,base)
    if previous is None:return []
    if not validate(previous,base):raise ValueError('previous unsuccessful')
    if (previous['qa'],previous['key'])!=(current['qa'],current['key']):
        raise ValueError('previous harness mismatch')
    return sorted(k for k in base if previous['matrix']['results'][k]=='FIXED' and current['matrix']['results'][k]=='KNOWN_FAIL')

def fingerprint(root):
    h=hashlib.sha256()
    for p in (root/'qa/upstream-watch/watch.py',root/WORKFLOW):
        h.update(p.read_bytes())
    return h.hexdigest()

def gh(*args):
    return subprocess.check_output(['gh',*args],text=True,timeout=40)

def previous_receipt(repo,branch,key,base):
    # Only successful runs of this workflow on the same branch can establish reuse.
    # Skipped runs carry no receipt. Expired artifacts cause replay, never a skip.
    runs=json.loads(gh('api',f'repos/{repo}/actions/runs?status=success&per_page=100'))['workflow_runs']
    for run in runs:
        if run.get('path')!=WORKFLOW or run.get('head_branch')!=branch:continue
        if str(run['id'])==os.environ.get('GITHUB_RUN_ID'):continue
        artifacts=json.loads(gh('api',f"repos/{repo}/actions/runs/{run['id']}/artifacts"))['artifacts']
        matches=[a for a in artifacts if a['name']==ARTIFACT and not a['expired']]
        if not matches:continue
        if len(matches)!=1:raise ValueError('ambiguous receipt artifact')
        with tempfile.TemporaryDirectory() as d:
            gh('run','download',str(run['id']),'-R',repo,'-n',ARTIFACT,'-D',d)
            r=json.loads((Path(d)/'receipt.json').read_text())
        if r.get('qa')!=QA or r.get('key')!=key:continue
        if not validate(r,base):raise ValueError('successful run contains unsuccessful receipt')
        return r,run['id']
    return None,None

def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['plan','finish'])
    p.add_argument('harness',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    base=json.loads((a.harness/BASELINE).read_text())['results']
    if len(base)!=325 or Counter(base.values())!={'PASS':294,'KNOWN_FAIL':31}:raise ValueError('baseline mismatch')
    key=fingerprint(root)
    if a.stage=='plan':
        line=subprocess.check_output(['git','ls-remote','--exit-code',UPSTREAM,'refs/heads/main'],text=True,timeout=30).strip()
        source,ref=line.split()
        if ref!='refs/heads/main' or not re.fullmatch('[0-9a-f]{40}',source):raise ValueError('upstream identity')
        previous,run_id=previous_receipt(os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_REF_NAME'],key,base)
        skip=previous is not None and reusable(previous,source,QA,key,base)
        plan={'source':source,'qa':QA,'key':key,'previous':previous,'previous_run':run_id,'skip':skip}
        a.output.mkdir(parents=True,exist_ok=False)
        (a.output/'plan.json').write_text(json.dumps(plan,indent=2))
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write(f"source={source}\nskip={str(skip).lower()}\n")
        print(f"UPSTREAM={source} QA={QA} SKIP={skip} PREVIOUS_RUN={run_id}")
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            f.write(f"Upstream: `{source}`\n\n"+(f"Unchanged; verified receipt from run {run_id}. No replay.\n" if skip else "Replay required.\n"))
        return 0
    plan=json.loads((a.output/'plan.json').read_text())
    if plan['skip'] or plan['qa']!=QA or plan['key']!=key:raise ValueError('plan mismatch')
    receipt={k:plan[k] for k in ('source','qa','key')}
    receipt['matrix']=json.loads((a.output/'matrix/summary.json').read_text())
    (a.output/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    good=validate(receipt,base)
    returned=compare(receipt,plan['previous'],base)
    counts=receipt['matrix']['counts']
    fixed=sorted(k for k,v in receipt['matrix']['results'].items() if v=='FIXED')
    regressions=sorted(k for k,v in receipt['matrix']['results'].items() if v=='REGRESSION')
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        f.write(f"Matrix: `{json.dumps(counts,sort_keys=True)}`\n\n")
        for label,items in [('Fixed vs baseline',fixed),('New regressions',regressions),('Previously fixed, now recurring',returned)]:
            f.write(f"### {label}\n"+(''.join(f"- `{x}`\n" for x in items) or 'None\n')+'\n')
    print('WATCH_RESULT',counts,'REAPPEARED',returned)
    return int(not good or bool(returned))

if __name__=='__main__':raise SystemExit(main())
