"""Manual, Linux-only replay using actual upstream cache read/write helpers."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from cache_commit import verify

ROOT=Path(__file__).resolve().parents[2]
REV='26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3'

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-cache-replay-') as td:
        src=Path(td)
        archive=subprocess.check_output(['git','-C',str(ROOT),'archive',REV])
        subprocess.run(['tar','-xf','-','-C',td],input=archive,check=True)
        target=src/'internal/app/research_cache_commit_test.go'
        if target.exists():raise ValueError('fixture collision')
        target.write_bytes((ROOT/'qa/concurrency/cache_commit_test.go.txt').read_bytes())
        env=dict(os.environ);env.pop('RESEARCH_CACHE_ACTOR',None)
        proc=subprocess.run(['go','test','-mod=readonly','-race','-count=1','-v','-timeout=90s','./internal/app','-run','^TestResearchCache(CommitSchedules|ProcessLock)$'],cwd=src,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        raw=proc.stdout
        (out/'native.txt').write_text(raw)
        if proc.returncode or 'WARNING: DATA RACE' in raw:raise ValueError('native failure')
        if sorted(s for s in raw.splitlines() if s.startswith('PROCESS_LOCK_OK '))!=['PROCESS_LOCK_OK A','PROCESS_LOCK_OK B']:
            raise ValueError('process lock census')
    rows=[json.loads(s[10:]) for s in raw.splitlines() if s.startswith('CACHE_ROW ')]
    counts=verify(rows)
    summary=dict(source=REV,cases=len(rows),lost=counts,process_lock_controls=2)
    (out/'rows.json').write_text(json.dumps(sorted(rows,key=lambda r:(r['mode'],r['schedule'])),indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':main()
