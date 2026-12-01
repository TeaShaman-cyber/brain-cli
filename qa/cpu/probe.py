"""Loopback CPU model protocol capture and controlled replay (stdlib only)."""
import argparse
import contextlib
import hashlib
import http.server
import json
import os
import pathlib
import subprocess
import threading
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("binary", type=pathlib.Path)
parser.add_argument("endpoint")
parser.add_argument("model")
parser.add_argument("output", type=pathlib.Path)
args = parser.parse_args()
assert args.endpoint.startswith("http://127.0.0.1:")
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
binary = args.binary.resolve()
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
results = []
native = {}


def call(base, command, suffix, cache):
    config = out / (suffix + ".yaml")
    config.write_text(f"base_url: {base}/v1\napi_key: fixture\nretry_max: 0\nrequire_finish_reason: true\ntimeout_seconds: 90\n")
    config.chmod(0o600)
    env = {k: v for k, v in os.environ.items() if not k.startswith("BRAIN_")}
    env.update(BRAIN_CONFIG=str(config), XDG_CACHE_HOME=str(cache), BRAIN_LANG="en")
    return subprocess.Popen([str(binary), *command], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)


def finish(proc):
    try:
        stdout, stderr = proc.communicate(timeout=110)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
    return {"exit": proc.returncode, "json": json.loads(stdout), "stderr": stderr}


@contextlib.contextmanager
def serve(respond):
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            request = self.rfile.read(int(self.headers["Content-Length"]))
            self.reply(request)
        def do_GET(self):
            self.reply(None)
        def reply(self, request):
            body, kind = respond(self.path, request)
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)


def upstream(path, request):
    assert path in ("/v1/chat/completions", "/v1/models"), path
    req = urllib.request.Request(args.endpoint + path, data=request,
                                 headers={"Content-Type": "application/json"})
    with opener.open(req, timeout=85) as response:
        return response.read(), response.headers.get("Content-Type")


def record(path, request):
    body, kind = upstream(path, request)
    assert path == "/v1/chat/completions"
    assert not native
    native.update(body=body, kind=kind)
    (out / "native.sse").write_bytes(body)
    (out / "native-request.json").write_bytes(request)
    return body, kind


ask = ["ask", "--json", "-m", args.model, "--max-output-tokens", "24",
       "Reply with a short sentence about the sky."]
direct = finish(call(args.endpoint, ask, "direct", out / "direct-cache"))
results.append({"case": "direct_native", **direct})
with serve(record) as base:
    captured = finish(call(base, ask, "captured", out / "capture-cache"))
results.append({"case": "captured_native", **captured})
assert "text/event-stream" in native["kind"]
body = native["body"]
lines = body.splitlines(keepends=True)
chunks = []
for i, line in enumerate(lines):
    if line.startswith(b"data:") and line[5:].strip() != b"[DONE]":
        chunks.append((i, json.loads(line[5:].strip())))
terminal = [(i, ch) for i, ch in chunks if ch.get("choices") and ch["choices"][0].get("finish_reason")]
assert len(terminal) == 1, terminal
index, terminal_obj = terminal[0]
assert any(ch.get("choices") and ch["choices"][0].get("delta", {}).get("content") for _, ch in chunks)
expected_reason = terminal_obj["choices"][0]["finish_reason"]
assert direct["exit"] == captured["exit"] == 0
assert captured["json"]["finish_reason"] == expected_reason
assert captured["json"]["content"]
assert direct["json"]["content"]
native_text = "".join(ch["choices"][0].get("delta", {}).get("content") or "" for _, ch in chunks if ch.get("choices"))
assert captured["json"]["content"] == native_text


def replay(name, payload):
    calls = []
    def reply(path, request):
        assert path == "/v1/chat/completions"
        calls.append(path)
        return payload, native["kind"]
    (out / (name + ".sse")).write_bytes(payload)
    with serve(reply) as base:
        result = finish(call(base, ask, name, out / (name + "-cache")))
    result.update(case=name, requests=len(calls), sha256=hashlib.sha256(payload).hexdigest())
    results.append(result)
    assert len(calls) == 1
    return result


def replace(payload):
    return b"".join(lines[:index] + [payload] + lines[index+1:])


same = replay("exact_replay", body)
assert same["exit"] == 0
assert same["json"]["content"] == native_text
assert same["json"]["finish_reason"] == expected_reason

# Synthetic extension, using the original real terminal JSON rather than a made-up answer.
obj = {"metadata": {"usage": {"total_tokens": 99}}, **terminal_obj}
assert terminal_obj.get("metadata") is None
single = b"data: " + json.dumps(obj, separators=(",", ":")).encode() + b"\n"
tail = json.dumps(terminal_obj, separators=(",", ":"))[1:]
multi = ('data: {\ndata: "metadata":\ndata: {"usage":{"total_tokens":99}}\ndata: , ' + tail + "\n").encode()
assert json.loads(single[5:]) == json.loads(b"\n".join(x[5:] for x in multi.splitlines()))
s = replay("synthetic_nested_single", replace(single))
m = replay("synthetic_nested_multi", replace(multi))
assert s["exit"] == 0 and s["json"]["content"] == native_text
# Not a gate demanding the defect: record if it is fixed on a newer source.
assert m["exit"] in (0, 5)
if m["exit"] == 5:
    assert m["json"]["error"]["type"] == "incomplete"
else:
    assert m["json"]["content"] == native_text

cut = json.loads(json.dumps(terminal_obj))
cut["choices"][0]["finish_reason"] = None
r = replay("synthetic_cut", replace(b"data: " + json.dumps(cut).encode() + b"\n"))
assert r["exit"] == 5 and r["json"]["error"]["type"] == "incomplete"

# Two distinct URL keys forwarded to one genuine CPU server. Barrier controls
# delivery of its real /models responses; it does not fabricate the model list.
def cache_probe(parallel):
    cache = out / ("parallel-cache" if parallel else "sequential-cache")
    barrier = threading.Barrier(2, timeout=30)
    calls = []
    def models(path, request):
        assert path == "/v1/models" and request is None
        payload, kind = upstream(path, None)
        calls.append(json.loads(payload))
        if parallel:
            barrier.wait()
        return payload, kind
    command = ["models", "--refresh", "--json"]
    with serve(models) as a, serve(models) as b:
        procs = []
        try:
            procs.append(call(a, command, ("p" if parallel else "s")+"-a", cache))
            if parallel:
                procs.append(call(b, command, "p-b", cache))
                rr = [finish(p) for p in procs]
            else:
                rr = [finish(procs[0])]
                procs.append(call(b, command, "s-b", cache))
                rr.append(finish(procs[1]))
        finally:
            for proc in procs:
                if proc.poll() is None:
                    proc.kill()
                    proc.communicate()
        assert len(calls) == 2 and all(r["exit"] == 0 for r in rr)
        keys = sorted(json.loads((cache / "brain/models.json").read_text())["entries"])
        assert set(keys) <= {a+"/v1", b+"/v1"}
        assert all(args.model in r["json"]["models"] for r in rr)
        assert len(keys) in (1, 2)
        return {"case": "cache_parallel" if parallel else "cache_sequential",
                "entries": len(keys), "expected_entries": 2, "actual_gateway_responses": calls,
                "commands": rr}


results.append(cache_probe(False))
results.append(cache_probe(True))
assert results[-2]["entries"] == 2
summary = {"model": args.model, "native_sha256": hashlib.sha256(body).hexdigest(),
           "native_finish_reason": expected_reason, "native_chunks": len(chunks), "results": results}
(out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n")
print(json.dumps({"model": args.model, "native_finish": expected_reason,
                  "native_chunks": len(chunks), "cases": [
                      {"case": r["case"], "exit": r.get("exit"), "entries": r.get("entries")} for r in results]}))
