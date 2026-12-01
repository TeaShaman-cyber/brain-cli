"""Public CPU SSE replay via real loopback proxy and pinned reviewer custody modules."""
import errno
import hashlib
import http.client
import http.server
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager

from response_journal import ResponseJournal
from stream_evidence import StreamEvidence, read_sse

def sha(b):
    return hashlib.sha256(b).hexdigest()

@contextmanager
def serve(handler):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join(3)

def trial(binary, payload, case, directory):
    requests, receipts = [], []
    class Origin(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def do_POST(self):
            assert self.path == "/v1/chat/completions"
            request = self.rfile.read(int(self.headers["Content-Length"]))
            requests.append(sha(request))
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            self.wfile.write(payload)
    class Proxy(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            conn = http.client.HTTPConnection("127.0.0.1", origin_port, timeout=10)
            try:
                conn.request("POST", self.path, body, {"Content-Type":"application/json"})
                response = conn.getresponse()
                row = {"http": response.status, "tools": [], "model": "phi4-mini-q4"}
                ev = StreamEvidence(row)
                events, parts = [], []
                start = time.monotonic()
                for line, event in read_sse(response, ev):
                    parts.append(line)
                    if event is not None:
                        events.append(event)
                received = b"".join(parts)
                ev.finish(start, time.monotonic())
                # read_sse stops at DONE, so preserve trailing bytes for exact replay.
                received += response.read()
                row["response_sha256"] = sha(received)
                assert received == payload
                fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    if row["stream_done"] and row.get("finish") == "stop" and not ev.proposed:
                        row["journal_sha256"] = ResponseJournal(fd, sha(b"public tea fixture")).save(row, events, body)
                        row["capture"] = "SAVED"
                    else:
                        row["capture"] = "NOT_ELIGIBLE"
                finally:
                    os.close(fd)
                # Record custody before sending content; WRITTEN is not CLI acceptance.
                self.send_response(response.status)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()
                self.wfile.write(received)
                self.wfile.flush()
                row["proxy_delivery"] = "WRITTEN"
                receipts.append(row)
            finally:
                conn.close()
    with serve(Origin) as origin_port, serve(Proxy) as proxy_port:
        cfg = directory / "config.yaml"
        cfg.write_text(f"base_url: http://127.0.0.1:{proxy_port}/v1\napi_key: fixture\nretry_max: 0\n")
        cfg.chmod(0o600)
        env = {k:v for k,v in os.environ.items() if not k.startswith("BRAIN_")}
        env.update(BRAIN_CONFIG=str(cfg), BRAIN_LANG="en", XDG_CACHE_HOME=str(directory))
        cmd = [binary,"ask","-m","phi4-mini-q4","public tea fixture","--json"]
        if case == "stdout_enospc":
            with open("/dev/full","wb",buffering=0) as sink:
                try: sink.write(b"probe")
                except OSError as e: assert e.errno == errno.ENOSPC
                else: raise AssertionError("not a failing sink")
                result = subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,stdout=sink,stderr=subprocess.PIPE,timeout=10)
            output = b""
        else:
            result = subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=10)
            output = result.stdout
    assert len(requests)==len(receipts)==1
    row=receipts[0]
    saved=directory/"provider-final.json"
    journal=json.loads(saved.read_text()) if saved.exists() else None
    if journal:
        assert saved.stat().st_mode & 0o777 == 0o600
        assert journal["wire_sha256"] == requests[0]
        assert journal["prompt_sha256"] == sha(b"public tea fixture")
        assert row["journal_sha256"] == sha(saved.read_bytes())
        assert journal["final_sha256"] == sha(journal["final_content"].encode())
    native=json.loads(output) if output else None
    if case == "normal":
        assert journal and result.returncode==0
        assert native["content"] == journal["final_content"] and native["finish_reason"]=="stop"
    elif case == "stdout_enospc":
        assert journal and not output
    elif case == "missing_done":
        assert not journal and row["finish"]=="stop"
    elif case == "missing_finish":
        assert not journal and result.returncode!=0
    return {"case":case,"requests":len(requests),"response_sha256":row["response_sha256"],
            "response_bytes":len(payload),"finish":row.get("finish"),"done":row["stream_done"],
            "usage":row.get("usage"),"custody":row["capture"],"proxy_delivery":row["proxy_delivery"],
            "cli_exit":result.returncode,"stdout_bytes":len(output),
            "final_sha256":journal["final_sha256"] if journal else None,
            "native_exact":(bool(native and native.get("content")==journal["final_content"]) if journal else None),
            "native_content_sha256":sha(native["content"].encode()) if native and isinstance(native.get("content"),str) else None,
            "error":native.get("error") if native else None}

def main():
    binary=str(Path(sys.argv[1]).resolve())
    results=[]
    for name in sys.argv[2:]:
        raw=Path(name).read_bytes()
        stop=next(line for line in raw.splitlines(keepends=True) if b'"finish_reason":"stop"' in line)
        variants={"normal":raw,"stdout_enospc":raw,
                  "missing_done":raw.split(b"data: [DONE]")[0],
                  "missing_finish":raw.split(stop)[0]}
        for case,payload in variants.items():
            with tempfile.TemporaryDirectory() as d:
                row=trial(binary,payload,case,Path(d))
            results.append({"fixture":Path(name).name,"source_sha256":sha(raw),**row})
    print(json.dumps(results,indent=2))
if __name__=="__main__":
    main()
