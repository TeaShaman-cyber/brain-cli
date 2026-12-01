"""Loopback-only real CLI: capped download and invalid JSON beyond read cap."""
import hashlib
import http.server
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import zlib

CAP = 128 << 20
JSON_CAP = 1 << 20
ZERO = bytes(1 << 20)
def chunk(kind, data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
HEAD=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"\x00\x00\x00\x00"))
END=chunk(b"IEND",b"")
SMALL=HEAD+END
# A private ancillary PNG chunk, generated in bounded pieces; valid CRC and IEND.
# The large body is CAP+1 bytes, so exact-cap truncation removes the last byte.
PAD=CAP+1-len(HEAD)-len(END)-12
KIND=b"raNd"
crc=zlib.crc32(KIND)
for off in range(0,PAD,len(ZERO)):
    crc=zlib.crc32(ZERO[:min(PAD-off,len(ZERO))],crc)
BIG_PREFIX=HEAD+struct.pack(">I",PAD)+KIND
BIG_TAIL=struct.pack(">I",crc)+END
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*_): pass
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        data=json.dumps({"data":[{"url":"http://"+self.headers["Host"]+"/image"}]}).encode()
        self.send_response(200);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        mode=self.server.mode
        if self.path.endswith("/models"):
            data=b'{"data":[{"id":"fixture"}]}'
            if mode=="large":data+=b" "*(JSON_CAP-len(data))+b"!"
            self.send_response(200);self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
            return
        assert self.path=="/image"
        self.send_response(200);self.send_header("Content-Type","image/png")
        self.send_header("Content-Length",str(CAP+1 if mode=="large" else len(SMALL)));self.end_headers()
        if mode=="small":self.wfile.write(SMALL);return
        try:
            self.wfile.write(BIG_PREFIX)
            for off in range(0,PAD,len(ZERO)):self.wfile.write(ZERO[:min(PAD-off,len(ZERO))])
            self.wfile.write(BIG_TAIL)
        except (BrokenPipeError,ConnectionResetError):
            pass
def main():
    binary=str(Path(sys.argv[1]).resolve())
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    rows=[]
    try:
        for cmd in ("models","draw"):
            for mode in ("small","large"):
                server.mode=mode
                with tempfile.TemporaryDirectory() as d:
                    root=Path(d);cfg=root/"config.yaml"
                    cfg.write_text(f"base_url: http://127.0.0.1:{server.server_port}/v1\napi_key: fixture\nretry_max: 0\ntimeout_seconds: 30\ndraw:\n  model: fixture\n  base_url: http://127.0.0.1:{server.server_port}\n  api_key: fixture\n  type: openai\n")
                    cfg.chmod(0o600)
                    env={k:v for k,v in os.environ.items() if not k.startswith("BRAIN_")}
                    env.update(BRAIN_CONFIG=str(cfg),BRAIN_LANG="en",XDG_CACHE_HOME=d,TMPDIR=d)
                    args=[binary,cmd,"--json"]+(["--refresh"] if cmd=="models" else ["fixture"])
                    result=subprocess.run(args,cwd=d,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=45)
                    row={"command":cmd,"mode":mode,"exit":result.returncode}
                    if result.returncode==0:
                        payload=json.loads(result.stdout)
                        if cmd=="models":
                            assert payload["models"]==["fixture"]
                            row.update(expected_wire_bytes=(JSON_CAP+1 if mode=="large" else len(b'{"data":[{"id":"fixture"}]}')),accepted_models=payload["models"])
                        else:
                            path=Path(payload["saved_path"]);assert path.is_relative_to(root)
                            size=path.stat().st_size
                            with path.open("rb") as f:
                                digest=hashlib.file_digest(f,"sha256").hexdigest()
                                f.seek(-len(END),2);tail=f.read()
                            row.update(expected_wire_bytes=CAP+1 if mode=="large" else len(SMALL),saved_bytes=size,sha256=digest,complete_iend=tail==END)
                            assert size==(CAP if mode=="large" else len(SMALL))
                            assert (tail==END)==(mode=="small")
                            if mode=="small":assert digest==hashlib.sha256(SMALL).hexdigest()
                    if mode=="small":assert result.returncode==0
                    rows.append(row)
                    print(json.dumps(row),flush=True)
    finally:
        server.shutdown();server.server_close()
    sys.exit(any(r["mode"]=="large" and r["exit"]==0 for r in rows))
if __name__=="__main__":main()
