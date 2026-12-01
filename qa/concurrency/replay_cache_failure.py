"""Process-level crash and injected I/O failure replay, isolated local files."""
import fcntl,json,os,select,signal,subprocess,sys,tempfile
from pathlib import Path
from cache_failure import generate,expected

ROOT=Path(__file__).resolve().parents[2]
REV='26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3'
OLD={'entries':{'seed':{'fetched_at':'1970-01-01T00:00:01Z','models':['fixture-seed']}}}
NEW={'entries':dict(OLD['entries'],new={'fetched_at':'1970-01-01T00:00:02Z','models':['fixture-new']})}

def run(binary,root,kind,phase):
    directory=root/'brain';directory.mkdir(parents=True)
    path=directory/'models.json';old_bytes=json.dumps(OLD).encode();path.write_bytes(old_bytes)
    env=dict(os.environ,XDG_CACHE_HOME=str(root),RESEARCH_FAILURE_KIND=kind,RESEARCH_FAILURE_PHASE=phase,GORACE='atexit_sleep_ms=0')
    p=subprocess.Popen([str(binary),'-test.run=^TestResearchCacheFailureChild$'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    prefix=b''
    try:
        if kind=='kill':
            if not select.select([p.stdout],[],[],8)[0]:raise ValueError('missing barrier')
            prefix=p.stdout.readline()
            if prefix!=f'CHECKPOINT {phase}\n'.encode():raise ValueError(prefix)
            p.kill()
        out,_=p.communicate(timeout=10)
        raw=(prefix+out).decode()
        if kind=='kill':
            assert p.returncode==-signal.SIGKILL,raw
        else:
            assert p.returncode==0 and 'RETURNED' in raw and 'PASS' in raw,raw
            if kind=='error':assert raw.count('INJECTED '+phase)==1,raw
        assert 'WARNING: DATA RACE' not in raw
        state=json.loads(path.read_bytes())
        want,residue=expected(kind,phase)
        assert state==(OLD if want=='old' else NEW),state
        if want=='old':assert path.read_bytes()==old_bytes
        temps=sorted(directory.glob('models-*.tmp'))
        assert len(temps)==residue,temps
        # Independently confirm the kernel released the stable lock.
        lock=directory/'models.lock'
        inode=lock.stat().st_ino
        with lock.open('r+b') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            fcntl.flock(f,fcntl.LOCK_UN)
        # A fresh process must be able to commit, without removing lock inode.
        recovery=subprocess.run([str(binary),'-test.run=^TestResearchCacheFailureChild$'],env=dict(env,RESEARCH_FAILURE_KIND='normal',RESEARCH_FAILURE_PHASE='none'),capture_output=True,text=True,timeout=10)
        assert recovery.returncode==0 and 'RETURNED' in recovery.stdout and 'PASS' in recovery.stdout,recovery
        assert json.loads(path.read_bytes())==NEW
        assert lock.stat().st_ino==inode
        assert sorted(directory.glob('models-*.tmp'))==temps
        return dict(kind=kind,phase=phase,exit=p.returncode,state=want,orphan_temps=residue,lock_released=True,recovery=True,stdout=raw,recovery_stdout=recovery.stdout)
    finally:
        if p.poll() is None:p.kill();p.communicate()

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-cache-failure-') as td:
        tmp=Path(td);src=tmp/'source';src.mkdir()
        archive=subprocess.check_output(['git','-C',str(ROOT),'archive',REV])
        subprocess.run(['tar','-xf','-','-C',str(src)],input=archive,check=True)
        generated=generate((src/'internal/app/modelscache.go').read_text())
        (out/'instrumented.go.txt').write_text(generated)
        for name,content in [('research_cache_instrumented_test.go',generated),('research_cache_failure_test.go',(ROOT/'qa/concurrency/cache_failure_test.go.txt').read_text())]:
            p=src/'internal/app'/name
            assert not p.exists()
            p.write_text(content)
        binary=tmp/'cache.test'
        build=subprocess.run(['go','test','-mod=readonly','-race','-c','-o',str(binary),'./internal/app'],cwd=src,capture_output=True,text=True,timeout=120)
        (out/'build.txt').write_text(build.stdout+build.stderr)
        assert build.returncode==0,build
        cases=[('kill',s) for s in ('locked','created','written','closed','renamed')]+[('error',s) for s in ('write','close','rename')]+[('normal','none')]
        rows=[run(binary,tmp/f'case-{i}',kind,phase) for i,(kind,phase) in enumerate(cases)]
    (out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    summary=dict(source=REV,cases=len(rows),old=sum(r['state']=='old' for r in rows),new=sum(r['state']=='new' for r in rows),orphan_cases=sum(bool(r['orphan_temps']) for r in rows),recovery=sum(r['recovery'] for r in rows))
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':main()
