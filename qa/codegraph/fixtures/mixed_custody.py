"""Actual subprocess cancellation and SSE metadata contracts, loopback only."""
import concurrent.futures, json, os, select, signal, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def run(binary, verb, mode, scenario, sig=None, blind=False, permissive=False):
    calls=[]
    lock=threading.Lock()
    release=threading.Event()
    usage={'prompt_tokens':7,'completion_tokens':3,'total_tokens':10}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            model=json.loads(self.rfile.read(int(self.headers['Content-Length'])))['model']
            with lock:calls.append(model)
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            def emit(x):
                self.wfile.write(('data: '+json.dumps(x,ensure_ascii=False)+'\n\n').encode())
                self.wfile.flush()
            emit({'choices':[{'delta':{'content':'answer-'+model,'reasoning_content':'thought-'+model}}]})
            if scenario=='mixed' and model=='m-b':
                release.wait(25);return
            if scenario=='middle-valid':
                emit({'choices':[{'delta':{'content':'middle'}}]})
            if scenario=='malformed':
                self.wfile.write(b'data: {"choices":[{"delta":{"content":"lost"}\n\n')
            if scenario!='incomplete':
                emit({'choices':[{'delta':{},'finish_reason':'stop'}]})
            emit({'choices':[],'usage':usage})
            self.wfile.write(b'data: [DONE]\n\n');self.wfile.flush()
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    srv.daemon_threads=True
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    p=None
    try:
        with tempfile.TemporaryDirectory() as td:
            cfg=Path(td)/'config.yaml'
            cfg.write_text(f'base_url: http://127.0.0.1:{srv.server_port}/v1\napi_key: fixture\ntimeout_seconds: 40\nretry_max: 0\nrequire_finish_reason: {str(not permissive).lower()}\n')
            cfg.chmod(0o600)
            env={k:v for k,v in os.environ.items() if not k.startswith('BRAIN_')}
            env.update(BRAIN_CONFIG=str(cfg),XDG_CACHE_HOME=td,LANG='en_US.UTF-8',NO_PROXY='127.0.0.1',no_proxy='127.0.0.1')
            args=[str(binary),verb,'-m','m-a' if verb=='ask' else 'm-a,m-b','fixture']
            if verb=='council':args+=['-r','1']
            if mode=='json':args+=['--json']
            if blind:args+=['--blind']
            p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            prefix=b''
            if sig:
                deadline=time.monotonic()+22
                while b'1/2 done' not in prefix:
                    remaining=deadline-time.monotonic()
                    assert remaining>0 and select.select([p.stderr],[],[],remaining)[0],('heartbeat missing',prefix)
                    chunk=os.read(p.stderr.fileno(),4096)
                    assert chunk,('early exit',prefix)
                    prefix+=chunk
                p.send_signal(sig)
            out,err=p.communicate(timeout=6)
            out=out.decode();err=(prefix+err).decode()
            want=0 if scenario!='incomplete' or permissive else 5
            assert p.returncode==want,(args,p.returncode,out,err)
            assert len(calls)==(1 if verb=='ask' else 2),calls
            if mode=='json':
                obj=json.loads(out)
                rows=obj.get('responses',obj.get('transcript',[obj]))
                if scenario=='mixed':
                    assert rows[0]['ok'] and rows[0]['content']=='answer-m-a' and rows[0]['thinking']=='thought-m-a' and rows[0]['usage']==usage
                    assert not rows[1]['ok'] and 'content' not in rows[1] and obj.get('error') is None
                elif scenario=='complete':
                    for r in rows:
                        assert r['finish_reason']=='stop' and r['usage']==usage and r['content'].startswith('answer-') and r['thinking'].startswith('thought-'),r
                elif scenario=='incomplete' and permissive:
                    for r in rows:
                        assert r.get('ok',True) and not r.get('finish_reason') and r['usage']==usage,r
                elif scenario=='incomplete':
                    assert obj['error']['code']==5 and obj['error']['type']=='incomplete',obj
                    assert all(not r['ok'] and r['error']['type']=='incomplete' for r in rows),obj
                elif scenario in ('malformed','middle-valid'):
                    assert obj['content']==('answer-m-amiddle' if scenario=='middle-valid' else 'answer-m-a') and obj['finish_reason']=='stop' and obj['usage']==usage,obj
            elif scenario=='mixed':
                assert 'answer-m-a' in out and 'answer-m-b' not in out
            return dict(verb=verb,mode=mode,scenario=scenario,signal=sig.name if sig else None,blind=blind,permissive=permissive,exit=p.returncode,calls=calls,warning='stream ended without finish_reason' in err,stdout=out,stderr=err)
    finally:
        if p is not None and p.poll() is None:p.kill();p.communicate()
        release.set();srv.shutdown();srv.server_close();thread.join()

def main():
    binary=Path(sys.argv[1]).resolve()
    cases=[(binary,'compare',mode,'mixed',sig) for mode in ('json','text') for sig in (signal.SIGINT,signal.SIGTERM)]
    cases += [(binary,verb,'json','complete') for verb in ('ask','compare','council')]
    cases += [(binary,verb,'json','incomplete',None,blind,permissive) for verb in ('compare','council') for blind in (False,True) for permissive in (False,True)]
    cases += [(binary,'ask','json',scenario) for scenario in ('middle-valid','malformed')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(lambda args:run(*args),cases):
            if row['scenario']=='incomplete' and row['permissive']:
                assert row['warning'] != row['blind'],row
            print(json.dumps(row,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
