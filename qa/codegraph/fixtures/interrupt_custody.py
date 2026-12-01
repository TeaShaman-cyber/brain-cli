"""Linux process-level signal and response custody checks. Loopback only."""
import argparse, json, os, signal, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def trial(binary, verb, phase, sig, mode):
    lock=threading.Lock()
    ready=threading.Event()
    release=threading.Event()
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            model=data['model']
            with lock:
                requests.append(model)
                n=len(requests)
            # Round 2 request is a causal barrier: both round 1 results recorded.
            if phase=='backoff':
                self.send_response(429)
                self.send_header('Retry-After','10')
                self.end_headers()
                self.wfile.write(b'fixture rate limit')
                return
            complete=phase=='later' and n<=2
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            chunk={'choices':[{'delta':{'content':('paid-'+model) if complete else 'unfinished'}}]}
            self.wfile.write(('data: '+json.dumps(chunk)+'\n\n').encode())
            if complete:
                self.wfile.write(b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n')
                self.wfile.flush()
                return
            self.wfile.flush()
            if n== (3 if phase=='later' else (1 if verb=='ask' else 2)):
                ready.set()
            release.wait(12)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads=True
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    p=None
    try:
        with tempfile.TemporaryDirectory() as td:
            cfg=Path(td)/'config.yaml'
            cfg.write_text(f'base_url: http://127.0.0.1:{server.server_port}/v1\napi_key: fixture\ntimeout_seconds: 20\nretry_max: 2\n')
            cfg.chmod(0o600)
            env={k:v for k,v in os.environ.items() if not k.startswith('BRAIN_')}
            env.update(BRAIN_CONFIG=str(cfg),XDG_CACHE_HOME=td,LANG='en_US.UTF-8',NO_PROXY='127.0.0.1',no_proxy='127.0.0.1')
            args=[str(binary),verb,'-m','m-a' if verb=='ask' else 'm-a,m-b','fixture']
            if verb=='council':args+=['-r','3','--order','fixed']
            if mode=='json':args+=['--json']
            if mode=='stream':args+=['--stream']
            p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
            err_prefix=b''
            if phase=='backoff':
                import select
                deadline=time.monotonic()+8
                want=1 if verb=='ask' else 2
                while err_prefix.count(b'until retry')<want:
                    remaining=deadline-time.monotonic()
                    if remaining<=0 or not select.select([p.stderr],[],[],remaining)[0]:raise AssertionError(('backoff barrier missing',err_prefix))
                    chunk=os.read(p.stderr.fileno(),4096)
                    if not chunk:raise AssertionError(('premature exit',err_prefix))
                    err_prefix+=chunk
            elif not ready.wait(8):raise AssertionError(('barrier not reached',verb,phase,requests))
            prefix=b''
            if mode=='stream':
                import select
                if not select.select([p.stdout],[],[],3)[0]:raise AssertionError('no streamed prefix')
                prefix=os.read(p.stdout.fileno(),4096)
                assert prefix==b'unfinished',prefix
            start=time.monotonic()
            p.send_signal(sig)
            out,err=p.communicate(timeout=6)
            elapsed=time.monotonic()-start
            out=(prefix+out).decode();err=(err_prefix+err).decode()
            assert p.returncode==130,(verb,phase,sig,p.returncode,out,err)
            expected=3 if phase=='later' else 1 if verb=='ask' else 2
            assert len(requests)==expected,(requests,expected)
            if mode=='json':
                obj=json.loads(out)
                assert obj['error']['code']==130 and obj['error']['type']=='interrupted',obj
                if verb=='council':
                    assert obj['status']=='interrupted',obj
                    good=[r['content'] for r in obj['transcript'] if r['ok']]
                    assert good==(['paid-m-a','paid-m-b'] if phase=='later' else []),obj
                elif verb=='compare':
                    assert not any(r['ok'] for r in obj['responses']),obj
            elif phase=='later':
                assert 'paid-m-a' in out and 'paid-m-b' in out and 'unfinished' not in out,out
            elif mode=='stream':
                assert out=='unfinished',out
            else:
                assert not out,out
            return dict(verb=verb,phase=phase,signal=sig.name,mode=mode,exit=p.returncode,requests=requests,elapsed=round(elapsed,4),stdout=out,stderr=err)
    finally:
        if p is not None and p.poll() is None:p.kill();p.communicate()
        release.set()
        server.shutdown();server.server_close();thread.join()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('binary',type=Path)
    args=parser.parse_args()
    cases=[('ask','first','json'),('ask','first','stream'),('compare','first','json'),('council','first','json'),('council','later','json'),('council','later','text'),('ask','backoff','json'),('compare','backoff','json'),('council','backoff','json')]
    for sig in (signal.SIGINT,signal.SIGTERM):
        for verb,phase,mode in cases:
            print(json.dumps(trial(args.binary.resolve(),verb,phase,sig,mode)),flush=True)
if __name__=='__main__':main()
