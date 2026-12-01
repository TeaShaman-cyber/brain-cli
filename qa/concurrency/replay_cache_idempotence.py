"""Manual replay after real process death; exact source IO, synthetic versions."""
import hashlib,json,os,select,signal,subprocess,sys,tempfile
from pathlib import Path
from cache_failure import generate
from cache_replay import cases,expected

ROOT=Path(__file__).resolve().parents[2]
REV='26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3'
SEED={'fetched_at':'1970-01-01T00:00:00Z','models':['unrelated']}

def entry(v,s):
    return {'fetched_at':f'1970-01-01T00:00:0{v}Z','models':[s]}

def run(binary,root,phase,intervening,mode):
    d=root/'brain';d.mkdir(parents=True)
    p=d/'models.json';p.write_text(json.dumps({'entries':{'target':entry(0,'seed'),'other':SEED}}))
    def snapshot(v,s):
        assert json.loads(p.read_bytes())=={'entries':{'target':entry(v,s),'other':SEED}}
    env=dict(os.environ,XDG_CACHE_HOME=str(root),GORACE='atexit_sleep_ms=0')
    def child_env(m,v,s):
        return dict(env,RESEARCH_REPLAY_MODE=m,RESEARCH_REPLAY_VERSION=str(v),RESEARCH_REPLAY_PAYLOAD=s,RESEARCH_REPLAY_PHASE=phase)
    def call(m,v,s,want):
        q=subprocess.run([str(binary),'-test.run=^TestResearchCacheReplayChild$'],env=child_env(m,v,s),capture_output=True,text=True,timeout=10)
        assert q.returncode==0 and q.stdout.splitlines()==['OUTCOME '+want,'PASS'] and not q.stderr,q
        return q.stdout
    q=subprocess.Popen([str(binary),'-test.run=^TestResearchCacheReplayChild$'],env=child_env('first',1,'old'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        assert select.select([q.stdout],[],[],8)[0],'missing checkpoint'
        prefix=q.stdout.readline()
        assert prefix==f'CHECKPOINT {phase}\n'.encode(),prefix
        q.kill()
        rest,_=q.communicate(timeout=10)
        assert q.returncode==-signal.SIGKILL and not rest,(q.returncode,rest)
    finally:
        if q.poll() is None:q.kill();q.communicate()
    snapshot(*( (0,'seed') if phase=='closed' else (1,'old') ))
    logs=[prefix.decode()]
    if intervening!='none':
        v,s=(2,'newer') if intervening=='newer' else (1,'other')
        logs.append(call('blind',v,s,'applied'))
        snapshot(v,s)
    before=p.read_bytes()
    v,s,status=expected(phase,intervening,mode)
    logs.append(call(mode,1,'old',status))
    snapshot(v,s)
    if status!='applied':assert p.read_bytes()==before
    # A second guarded replay must not modify the current file, even if
    # the first replay was unconditional.
    after=p.read_bytes()
    inode=p.stat().st_ino
    repeat_status='superseded' if v>1 else 'already_current' if s=='old' else 'conflict'
    logs.append(call('guarded',1,'old',repeat_status))
    assert p.read_bytes()==after and p.stat().st_ino==inode
    return dict(phase=phase,intervening=intervening,mode=mode,version=v,value=s,outcome=status,first_exit=-signal.SIGKILL,pre_replay_sha256=hashlib.sha256(before).hexdigest(),repeat_outcome=repeat_status,logs=logs)

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-cache-idempotence-') as td:
        tmp=Path(td);src=tmp/'source';src.mkdir()
        archive=subprocess.check_output(['git','-C',str(ROOT),'archive',REV])
        subprocess.run(['tar','-xf','-','-C',str(src)],input=archive,check=True)
        generated=generate((src/'internal/app/modelscache.go').read_text())
        for name,content in [('research_cache_instrumented_test.go',generated),('research_cache_failure_test.go',(ROOT/'qa/concurrency/cache_failure_test.go.txt').read_text()),('research_cache_replay_test.go',(ROOT/'qa/concurrency/cache_replay_test.go.txt').read_text())]:
            p=src/'internal/app'/name
            assert not p.exists()
            p.write_text(content)
        binary=tmp/'cache.test'
        build=subprocess.run(['go','test','-mod=readonly','-race','-c','-o',str(binary),'./internal/app'],cwd=src,capture_output=True,text=True,timeout=120)
        (out/'build.txt').write_text(build.stdout+build.stderr)
        assert build.returncode==0,build
        rows=[run(binary,tmp/f'case-{i}',*c) for i,c in enumerate(cases())]
        (out/'instrumented.go.txt').write_text(generated)
    # Two distinct crash histories converge to exactly the same visible state
    # after another writer replaces the target. Current state alone is not
    # evidence of the original operation's historical completion.
    pairs=0
    for intervening in ('newer','conflict'):
        for mode in ('blind','guarded'):
            a,b=[r for r in rows if r['intervening']==intervening and r['mode']==mode]
            assert a['phase']!=b['phase']
            assert a['pre_replay_sha256']==b['pre_replay_sha256']
            pairs+=1
    (out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    summary=dict(source=REV,cases=len(rows),stable_repeats=len(rows),indistinguishable_history_pairs=pairs,blind_overwrites=sum(r['mode']=='blind' and r['intervening']!='none' for r in rows),guarded_overwrites=sum(r['mode']=='guarded' and r['intervening']!='none' and r['value']=='old' for r in rows),guarded_outcomes={s:sum(r['mode']=='guarded' and r['outcome']==s for r in rows) for s in ('applied','already_current','superseded','conflict')})
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':main()
