"""Loopback-only cross-process cache isolation reproduction. Pass a built brain binary."""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

binary = str(pathlib.Path(sys.argv[1]).resolve())


def probe(root, concurrent):
    arrived = threading.Barrier(2, timeout=10)
    servers = []
    processes = []
    def handler_for(model):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                assert self.path.endswith("/models")
                if concurrent:
                    arrived.wait()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"data": [{"id": model}]}).encode())
            def log_message(self, *_):
                pass
        return Handler
    def start(index, server):
        config = root / f"config-{index}.yaml"
        config.write_text(f"base_url: http://127.0.0.1:{server.server_port}/v1\napi_key: fixture\n")
        config.chmod(0o600)
        env = {k: v for k, v in os.environ.items() if not k.startswith("BRAIN_")}
        env.update(BRAIN_CONFIG=str(config), XDG_CACHE_HOME=str(root / "cache"), BRAIN_LANG="en")
        proc = subprocess.Popen([binary, "models", "--refresh", "--json"], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        processes.append(proc)
        return proc
    def finish(proc, index):
        out, err = proc.communicate(timeout=15)
        assert proc.returncode == 0, (proc.returncode, out, err)
        assert json.loads(out)["models"] == ["ab"[index]]
    try:
        for model in "ab":
            server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler_for(model))
            servers.append(server)
            threading.Thread(target=server.serve_forever, daemon=True).start()
        if concurrent:
            for i, server in enumerate(servers):
                start(i, server)
            for i, proc in enumerate(processes):
                finish(proc, i)
        else:
            for i, server in enumerate(servers):
                finish(start(i, server), i)
        entries = json.loads((root / "cache/brain/models.json").read_text())["entries"]
        expected = {f"http://127.0.0.1:{server.server_port}/v1": ["ab"[i]]
                    for i, server in enumerate(servers)}
        actual = {key: value["models"] for key, value in entries.items()}
        print(f"concurrent={concurrent} successful_commands=2 expected={len(expected)} actual={len(actual)}")
        return actual == expected
    finally:
        for proc in processes:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        for server in servers:
            server.shutdown()
            server.server_close()


with tempfile.TemporaryDirectory(prefix="brain-cache-graph-") as work:
    root = pathlib.Path(work)
    for name in ("sequential", "parallel"):
        (root / name).mkdir()
    assert probe(root / "sequential", False), "sequential control failed"
    if not probe(root / "parallel", True):
        print("LOST_UPDATE reproduced")
        sys.exit(1)
    print("cache isolation PASS")
