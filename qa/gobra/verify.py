"""Require semantic negative controls, not arbitrary nonzero exits."""
import json,re,sys
from pathlib import Path

def verify(root):
    rows=[]
    for arm in ('loops','obligations','invalid-invariant','overflow','invalid-post'):
        text=(root/'logs'/f'{arm}.txt').read_text()
        rc=int((root/'logs'/f'{arm}.exit').read_text())
        low=text.lower()
        good=arm in ('loops','obligations')
        # Gobra success/failure markers plus the expected semantic class.
        if good:
            ok=rc==0 and ('verification successful' in low or 'verification succeeded' in low or '0 errors' in low)
        else:
            needle={'invalid-invariant':'invariant','overflow':'overflow','invalid-post':'postcondition'}[arm]
            ok=rc==1 and needle in low and ('verification failed' in low or 'verification error' in low or 'error(s)' in low) and not any(x in low for x in ('parser error','parsing failed','type checking failed','exception in thread','outofmemoryerror'))
        rows.append(dict(arm=arm,exit=rc,expected='PASS' if good else 'REJECT',accepted=ok))
    result=dict(arms=rows,accepted=all(x['accepted'] for x in rows))
    (root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    if not result['accepted']:raise SystemExit(1)
if __name__=='__main__':verify(Path(sys.argv[1]))
