"""Isolated SQLite effect/receipt transactions and real process death; manual only."""
import itertools,json,os,select,signal,sqlite3,subprocess,sys,tempfile
from pathlib import Path
from operation_receipt import oracle,STRATEGIES,PHASES

def connect(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=5)
    c.execute('PRAGMA synchronous=FULL')
    return c

def init(path,journal):
    with connect(path) as c:
        assert c.execute('PRAGMA journal_mode='+journal).fetchone()[0]==journal
        c.executescript('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), n INTEGER NOT NULL); INSERT INTO state VALUES(1,0); CREATE TABLE receipt (id TEXT PRIMARY KEY, delta INTEGER NOT NULL, result INTEGER NOT NULL);')

def snapshot(path):
    with connect(path) as c:
        assert c.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        n=c.execute('SELECT n FROM state').fetchone()[0]
        rows={k:[d,r] for k,d,r in c.execute('SELECT id,delta,result FROM receipt')}
        return n,rows

def child(path,strategy,op,delta,phase):
    def checkpoint(p):
        if p==phase:
            print('CHECKPOINT '+p,flush=True)
            signal.pause()
            raise RuntimeError('unexpected signal return')
    with connect(path) as c:
        if phase=='contend':
            c.execute('PRAGMA busy_timeout=0')
            try:c.execute('BEGIN IMMEDIATE')
            except sqlite3.OperationalError as e:
                if e.sqlite_errorcode!=sqlite3.SQLITE_BUSY:raise
                print('BUSY',flush=True)
                c.execute('PRAGMA busy_timeout=5000')
                c.execute('BEGIN IMMEDIATE')
            else:raise RuntimeError('contention not observed')
        else:c.execute('BEGIN IMMEDIATE')
        prior=c.execute('SELECT delta,result FROM receipt WHERE id=?',(op,)).fetchone()
        if prior is not None:
            c.rollback()
            outcome=['replayed',prior[1]] if prior[0]==delta else ['conflict',None]
        else:
            n=c.execute('SELECT n FROM state').fetchone()[0]+delta
            def effect():c.execute('UPDATE state SET n=n+? WHERE id=1',(delta,))
            def receipt():c.execute('INSERT INTO receipt VALUES(?,?,?)',(op,delta,n))
            first,second=(receipt,effect) if strategy=='receipt_first' else (effect,receipt)
            first()
            if strategy!='atomic':c.commit()
            checkpoint('after_first')
            if strategy!='atomic':c.execute('BEGIN IMMEDIATE')
            second()
            checkpoint('before_commit')
            if phase=='hold':
                print('HELD',flush=True)
                assert sys.stdin.readline().strip()=='commit'
            c.commit()
            checkpoint('after_commit')
            outcome=['applied',n]
        print(json.dumps(outcome),flush=True)

def args(path,strategy,op,delta,phase):
    return [sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(path),strategy,op,str(delta),phase]

def barrier(p,want):
    assert select.select([p.stdout],[],[],8)[0],('missing barrier',want)
    line=p.stdout.readline().decode().strip()
    assert line==want,(line,want)
    return line

def finish(p):
    out,err=p.communicate(timeout=10)
    assert p.returncode==0 and not err,(p.returncode,out,err)
    return json.loads(out)

def call(path,strategy,op,delta):
    p=subprocess.run(args(path,strategy,op,delta,'none'),capture_output=True,timeout=10)
    assert p.returncode==0 and not p.stderr,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout)

def crash_case(path,journal,strategy,phase,delta):
    init(path,journal)
    p=subprocess.Popen(args(path,strategy,'A',3,phase),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        log=barrier(p,'CHECKPOINT '+phase)
        p.kill()
        out,err=p.communicate(timeout=10)
        assert p.returncode==-signal.SIGKILL and not out and not err,(p.returncode,out,err)
    finally:
        if p.poll() is None:p.kill();p.communicate()
    n,r=snapshot(path)
    assert set(r)<= {'A'}
    crash=[n,r.get('A')]
    assert call(path,'atomic','B',10)==['applied',n+10]
    outcome=call(path,strategy,'A',delta)
    n2,r2=snapshot(path)
    assert set(r2)=={'A','B'} and r2['B']==[10,n+10]
    actual=dict(crash=crash,final=[n2,r2['A']],outcome=outcome)
    assert actual==oracle(strategy,phase,delta),(actual,strategy,phase,delta)
    before=snapshot(path)
    assert call(path,'atomic','A',delta)==(['replayed',r2['A'][1]] if r2['A'][0]==delta else ['conflict',None])
    assert snapshot(path)==before
    return dict(journal=journal,strategy=strategy,phase=phase,retry_delta=delta,**actual,first_exit=-signal.SIGKILL,checkpoint=log,consistent=n2==10+r2['A'][0])

def contention(path,journal,first,second):
    init(path,journal)
    a=subprocess.Popen(args(path,'atomic','A',first,'hold'),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    b=None
    try:
        barrier(a,'HELD')
        b=subprocess.Popen(args(path,'atomic','A',second,'contend'),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        barrier(b,'BUSY')
        a.stdin.write(b'commit\n');a.stdin.flush()
        assert finish(a)==['applied',first]
        want=['replayed',first] if first==second else ['conflict',None]
        assert finish(b)==want
        assert snapshot(path)==(first,{'A':[first,first]})
        return dict(journal=journal,first=first,second=second,busy=True,outcome=want,final=first)
    finally:
        for p in (a,b):
            if p is not None and p.poll() is None:p.kill();p.communicate()

def rollback_control(path,journal,order):
    init(path,journal)
    assert call(path,'atomic','seed',2)==['applied',2]
    before=snapshot(path)
    try:
        with connect(path) as c:
            c.execute('BEGIN IMMEDIATE')
            if order=='effect_first':
                c.execute('UPDATE state SET n=n+3 WHERE id=1')
                # The receipt violates the already existing primary key.
                c.execute("INSERT INTO receipt VALUES('seed',3,5)")
            else:
                c.execute("INSERT INTO receipt VALUES('A',3,5)")
                # The effect violates the singleton state constraint.
                c.execute('UPDATE state SET id=2,n=5 WHERE id=1')
    except sqlite3.IntegrityError as e:
        code=e.sqlite_errorname
        assert code==('SQLITE_CONSTRAINT_PRIMARYKEY' if order=='effect_first' else 'SQLITE_CONSTRAINT_CHECK'),code
    else:raise AssertionError('constraint failure missing')
    assert snapshot(path)==before
    assert call(path,'atomic','A',3)==['applied',5]
    assert snapshot(path)==(5,{'seed':[2,2],'A':[3,5]})
    return dict(journal=journal,order=order,error=code,rollback=True,recovery=True)

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-operation-receipts-') as td:
        root=Path(td)
        rows=[crash_case(root/f'crash-{i}.db',*c) for i,c in enumerate(itertools.product(('delete','wal'),STRATEGIES,PHASES,(3,4)))]
        controls=[contention(root/f'concurrent-{i}.db',*c) for i,c in enumerate(itertools.product(('delete','wal'),(3,4),(3,4)))]
        rollbacks=[rollback_control(root/f'rollback-{i}.db',*c) for i,c in enumerate(itertools.product(('delete','wal'),('effect_first','receipt_first')))]
    summary=dict(rollback_controls=len(rollbacks),sqlite=sqlite3.sqlite_version,cases=len(rows),inconsistent={s:sum(r['strategy']==s and not r['consistent'] for r in rows) for s in STRATEGIES},contention_controls=len(controls))
    (out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    (out/'contention.json').write_text(json.dumps(controls,indent=2)+'\n')
    (out/'rollback.json').write_text(json.dumps(rollbacks,indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':
    if sys.argv[1]=='--child':
        _,_,path,strategy,op,delta,phase=sys.argv
        child(path,strategy,op,int(delta),phase)
    else:main()
