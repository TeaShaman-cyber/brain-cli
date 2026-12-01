"""Linux local CLI regression: a FIFO is not a regular image file."""
import base64
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

def main():
    binary=str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        cfg=root/"config.yaml"
        cfg.write_text("base_url: http://127.0.0.1:1/v1\napi_key: fixture\n")
        cfg.chmod(0o600)
        env={k:v for k,v in os.environ.items() if not k.startswith("BRAIN_")}
        env.update(BRAIN_CONFIG=str(cfg),BRAIN_LANG="en",XDG_CACHE_HOME=d)
        png=root/"valid.png"
        png.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
        def args(p):
            return [binary,"ask","--dry-run","-m","fixture","-i",str(p),"hello"]
        for p,expected in [(png,0),(Path("/dev/zero"),1)]:
            r=subprocess.run(args(p),env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=5)
            assert r.returncode==expected,(r.returncode,r.stderr)
            if expected==0:json.loads(r.stdout)
            else:assert b"not a regular image file" in r.stderr
            print(f"control {p.name}: exit={r.returncode}",flush=True)
        blocked=0
        for i in range(2):
            fifo=root/f"pipe-{i}"
            os.mkfifo(fifo,0o600)
            with subprocess.Popen(args(fifo),env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
                try:
                    try:
                        _,err=p.communicate(timeout=2)
                        assert p.returncode==1 and b"not a regular image file" in err
                        print(f"fifo {i}: immediate rejection")
                    except subprocess.TimeoutExpired:
                        blocked+=1
                        # A nonblocking writer succeeds only if a reader is present.
                        # Opening it releases the blocked open; no data is written.
                        fd=os.open(fifo,os.O_WRONLY|os.O_NONBLOCK)
                        os.close(fd)
                        _,err=p.communicate(timeout=5)
                        assert p.returncode==1 and b"not a regular image file" in err,(p.returncode,err)
                        print(f"fifo {i}: blocked >2s without writer; after writer open exit={p.returncode}",flush=True)
                finally:
                    if p.poll() is None:p.kill();p.communicate()
        print(f"blocked={blocked}/2")
        return int(blocked>0)
if __name__=="__main__":sys.exit(main())
