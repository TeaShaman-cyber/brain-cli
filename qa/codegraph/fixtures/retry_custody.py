"""Finite retry/failover custody matrix against real Linux CLI, loopback only."""
import concurrent.futures, itertools, json, os, subprocess, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def run(binary, mode, prefix, failure, retries, recover, verb='ask', quiet=False, permissive=False):
    calls=[]
    lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            model=json.loads(self.rfile.read(int(self.headers['Content-Length'])))['model']
            with lock:
                calls.append(model)
                n=len(calls)
            success=(model=='m-b' or (recover and n>1)) and not permissive
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            def emit(x):
                self.wfile.write(('data: '+json.dumps(x)+'\n\n').encode())
            if success:
                emit({'choices':[{'delta':{'content':'FINAL-'+model,'reasoning_content':'GOOD-'+model},'finish_reason':'stop'}]})
                emit({'choices':[],'usage':{'prompt_tokens':5,'completion_tokens':2,'total_tokens':7}})
            else:
                delta={}
                if prefix in ('text','both'):delta['content']='PART-'+model
                if prefix in ('thinking','both'):delta['reasoning_content']='BAD-'+model
                if delta:emit({'choices':[{'delta':delta}]})
                if failure!='incomplete':
                    emit({'error':{'message':'fixture error','code':int(failure)}})
            self.wfile.write(b'data: [DONE]\n\n')
            self.wfile.flush()
    srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    srv.daemon_threads=True
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    try:
        with tempfile.TemporaryDirectory() as td:
            cfg=Path(td)/'config.yaml'
            cfg.write_text(f'base_url: http://127.0.0.1:{srv.server_port}/v1\napi_key: fixture\ntimeout_seconds: 12\nretry_max: {retries}\nrequire_finish_reason: {str(not permissive).lower()}\naliases:\n  fast:\n    models: [m-a, m-b]\n')
            cfg.chmod(0o600)
            env={k:v for k,v in os.environ.items() if not k.startswith('BRAIN_')}
            env.update(BRAIN_CONFIG=str(cfg),XDG_CACHE_HOME=td,LANG='en_US.UTF-8',NO_PROXY='127.0.0.1',no_proxy='127.0.0.1')
            args=[str(binary),verb,'-m','fast','fixture']
            if verb=='council':args+=['-r','1']
            if mode=='json':args+=['--json']
            if mode.startswith('stream'):args+=['--stream']
            if mode.endswith('thinking'):args+=['--show-thinking']
            if quiet:args+=['--quiet']
            p=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,env=env,timeout=16)
            out,err=p.stdout,p.stderr
            if permissive:
                assert p.returncode==0,(args,out,err)
                assert sorted(calls)==(['m-a'] if verb=='ask' else ['m-a','m-b']),calls
                obj=json.loads(out)
                rows=obj.get('responses',obj.get('transcript',[obj]))
                assert all(not r.get('finish_reason') and r.get('ok',True) for r in rows),obj
            else:
                blocked=mode.startswith('stream') and prefix in ('text','both')
                fatal=failure=='401'
                if blocked or fatal: expected=['m-a'];code=2 if fatal else 5
                elif failure=='404':expected=['m-a','m-b'];code=0
                elif retries and recover:expected=['m-a','m-a'];code=0
                else:expected=['m-a']*(1+retries)+['m-b'];code=0
                assert calls==expected and p.returncode==code,(mode,prefix,failure,retries,recover,calls,p.returncode,out,err)
                if mode=='json':
                    obj=json.loads(out)
                    if code==0:
                        assert obj['model']==expected[-1] and obj['content']=='FINAL-'+expected[-1] and obj['thinking']=='GOOD-'+expected[-1] and obj['usage']['total_tokens']==7,obj
                    else:assert obj['error']['code']==code and obj['content']=='',obj
                elif code==0:assert out=='FINAL-'+expected[-1]+'\n',out
                else:assert out==('PART-m-a' if blocked else ''),out
                if mode=='stream-thinking' and prefix in ('thinking','both'):
                    assert err.count('BAD-m-a')==calls.count('m-a')-(1 if code==0 and expected[-1]=='m-a' else 0),err
                    if code==0:assert 'GOOD-'+expected[-1] in err,err
                elif mode=='text-thinking':
                    assert 'BAD-' not in err,err
                    if code==0:assert 'GOOD-'+expected[-1] in err,err
            return dict(verb=verb,mode=mode,prefix=prefix,failure=failure,retries=retries,recover=recover,quiet=quiet,permissive=permissive,exit=p.returncode,calls=calls,warning='stream ended without finish_reason' in err,stdout=out,stderr=err)
    finally:
        srv.shutdown();srv.server_close();thread.join()

def main():
    binary=Path(sys.argv[1]).resolve()
    cases=[(binary,m,p,f,r,False) for m,p,f,r in itertools.product(('json','text-thinking','stream','stream-thinking'),('thinking','text','both'),('401','404','500','incomplete'),(0,1))]
    cases += [(binary,m,p,f,1,True) for m,p,f in itertools.product(('json','text-thinking','stream','stream-thinking'),('thinking','text','both'),('500','incomplete'))]
    cases += [(binary,'json','text','incomplete',0,False,v,q,True) for v,q in itertools.product(('ask','compare','council'),(False,True))]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for row in pool.map(lambda args:run(*args),cases):
            print(json.dumps(row),flush=True)
if __name__=='__main__':main()
