"""Actual CLI regression with an isolated loopback gateway and Linux ENOSPC."""
import errno
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

binary = str(pathlib.Path(sys.argv[1]).resolve())
calls = []
class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        calls.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(b'data: {"choices":[{"delta":{"content":"hello"}}]}\n\ndata: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n')
    def log_message(self, *_):
        pass

server = http.server.ThreadingHTTPServer(("127.0.0.1",0), Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
failures = 0
try:
    with tempfile.TemporaryDirectory() as d:
        cfg=pathlib.Path(d)/"config.yaml"
        cfg.write_text(f"base_url: http://127.0.0.1:{server.server_port}/v1\napi_key: fixture\nretry_max: 0\n")
        cfg.chmod(0o600)
        env={k:v for k,v in os.environ.items() if not k.startswith("BRAIN_")}
        env.update(BRAIN_CONFIG=str(cfg),BRAIN_LANG="en",XDG_CACHE_HOME=d)
        for flag in ("--dry-run","--json",None):
            cmd=[binary,"ask","-m","fixture","hello"]+([flag] if flag else [])
            control=subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
            assert control.returncode==0
            if flag=="--json": assert json.loads(control.stdout)["content"]=="hello"
            elif flag=="--dry-run": assert json.loads(control.stdout)["requested_model"]=="fixture"
            else: assert control.stdout.strip()=="hello"
            with open("/dev/full","wb",buffering=0) as sink:
                try: sink.write(b"probe")
                except OSError as e: assert e.errno==errno.ENOSPC
                else: raise AssertionError("not a failing sink")
                actual=subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,stdout=sink,stderr=subprocess.PIPE,text=True,timeout=10)
            print(f"{flag or 'text'}: control={control.returncode} ENOSPC={actual.returncode} stderr={actual.stderr!r}")
            failures+=actual.returncode==0
        assert len(calls)==4, len(calls)
        print(f"requests={len(calls)} false_successes={failures}")
finally:
    server.shutdown()
    server.server_close()
sys.exit(bool(failures))
