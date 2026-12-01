import hashlib,http.server,json,os,pathlib,subprocess,sys,tempfile,threading
binary=str(pathlib.Path(sys.argv[1]).resolve()); root=pathlib.Path(sys.argv[2])
for model in sorted(root.iterdir()):
    if not model.is_dir(): continue
    subprocess.run(['sha256sum','-c','SHA256SUMS'],cwd=model,check=True,stdout=subprocess.DEVNULL)
    expected=json.loads((model/'summary.json').read_text())
    text=next(x['json']['content'] for x in expected['results'] if x['case']=='exact_replay')
    reason=expected['native_finish_reason']
    for case in ('exact_replay','synthetic_nested_single','synthetic_nested_multi','synthetic_cut'):
        body=(model/(case+'.sse')).read_bytes(); calls=[]
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*a): pass
            def do_POST(self):
                assert self.path=='/v1/chat/completions'
                self.rfile.read(int(self.headers['Content-Length']));calls.append(1)
                self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        srv=http.server.HTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                cfg=pathlib.Path(d)/'config.yaml'
                cfg.write_text(f'base_url: http://127.0.0.1:{srv.server_port}/v1\napi_key: fixture\nretry_max: 0\nrequire_finish_reason: true\n')
                cfg.chmod(0o600)
                env={k:v for k,v in os.environ.items() if not k.startswith('BRAIN_')}
                env.update(BRAIN_CONFIG=str(cfg),BRAIN_LANG='en',XDG_CACHE_HOME=d)
                p=subprocess.run([binary,'ask','--json','-m',model.name,'fixture'],env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
                r=json.loads(p.stdout)
                ok=(p.returncode==5 and r['error']['type']=='incomplete') if case=='synthetic_cut' else (p.returncode==0 and r['content']==text and r['finish_reason']==reason)
                print(json.dumps(dict(model=model.name,case=case,exit=p.returncode,requests=len(calls),sha256=hashlib.sha256(body).hexdigest(),passed=ok and len(calls)==1)),flush=True)
                assert ok and len(calls)==1
        finally: srv.shutdown();srv.server_close();thread.join()
