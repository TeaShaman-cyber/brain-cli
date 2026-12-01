"""Replay counterfactual allocation algorithms on real files (manual only)."""
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from model import schedules
from allocation import variant

ROOT=Path(__file__).resolve().parents[2]

def verify_rows(rows):
    expected=set(product([False,True],[False,True],schedules()))
    ids=[(r['unique'],r['no_replace'],r['schedule']) for r in rows]
    if len(ids)!=len(expected) or set(ids)!=expected:
        raise ValueError('schedule census mismatch')
    for r in rows:
        u,n,s=r['unique'],r['no_replace'],r['schedule']
        if type(u) is not bool or type(n) is not bool or r!=dict(schedule=s,unique=u,no_replace=n,**variant(s,u,n)):
            raise ValueError('model mismatch: '+str(r))
    result=[]
    for u,n in product([False,True],repeat=2):
        subset=[r for r in rows if (r['unique'],r['no_replace'])==(u,n)]
        result.append(dict(unique=u,no_replace=n,cases=len(subset),
            violations=sum(bool(r['mismatches']+r['duplicates']) for r in subset),
            mismatches=sum(bool(r['mismatches']) for r in subset),
            duplicates=sum(bool(r['duplicates']) for r in subset)))
    return result

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-allocation-') as td:
        p=Path(td)/'allocation_test.go'
        p.write_bytes((ROOT/'qa/concurrency/allocation_test.go.txt').read_bytes())
        proc=subprocess.run(['go','test','-race','-count=1','-v',p.name],cwd=td,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        (out/'go-results.txt').write_text(proc.stdout)
        if proc.returncode or 'WARNING: DATA RACE' in proc.stdout or '--- PASS: TestPublicationControls' not in proc.stdout:
            raise ValueError('native test failure')
    rows=[json.loads(line[4:]) for line in proc.stdout.splitlines() if line.startswith('ROW ')]
    summary=verify_rows(rows)
    baseline=json.loads((ROOT/'qa/codegraph/evidence/draw-deterministic-18/replay/rows.json').read_text())
    actual=[{k:v for k,v in r.items() if k not in ('unique','no_replace')} for r in rows if not r['unique'] and not r['no_replace']]
    if sorted(actual,key=lambda r:r['schedule'])!=baseline:
        raise ValueError('original source witness parity failed')
    (out/'rows.json').write_text(json.dumps(sorted(rows,key=lambda r:(r['unique'],r['no_replace'],r['schedule'])),indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))
if __name__=='__main__':main()
