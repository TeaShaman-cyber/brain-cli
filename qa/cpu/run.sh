#!/usr/bin/env bash
set -euo pipefail
root="${1:?scratch directory}"
model="${2:?model alias}"
mkdir -p "$root/evidence"
cd "$root"
case "$model" in
  smollm2-135m)
    repo=bartowski/SmolLM2-135M-Instruct-GGUF
    rev=09816acd5d99df7be770d85ea30822623dab342c
    file=SmolLM2-135M-Instruct-Q4_K_M.gguf
    size=105454432
    sha=2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d ;;
  qwen2.5-0.5b)
    repo=Qwen/Qwen2.5-0.5B-Instruct-GGUF
    rev=9217f5db79a29953eb74d5343926648285ec7e67
    file=qwen2.5-0.5b-instruct-q4_k_m.gguf
    size=491400032
    sha=74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db ;;
  *) exit 2 ;;
esac
src="$(cd "$(dirname "$0")/../.." && pwd)"
# Same verified CPU runtime as Dreaming Worker heldout-premise-cpu.
curl --fail --location --proto '=https' --proto-redir '=https' --max-time 180 -o runtime.tar.gz https://github.com/ggml-org/llama.cpp/releases/download/b12849/llama-b12849-bin-ubuntu-x64.tar.gz
curl --fail --location --proto '=https' --proto-redir '=https' --max-time 300 -o weights.gguf "https://huggingface.co/$repo/resolve/$rev/$file"
test "$(stat -c %s weights.gguf)" = "$size"
printf '%s  %s\n' be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7 runtime.tar.gz "$sha" weights.gguf > evidence/model-runtime.sha256
sha256sum -c evidence/model-runtime.sha256
printf '%s\n' "$repo@$rev/$file" > evidence/model.txt
tar -xzf runtime.tar.gz --no-same-owner --no-same-permissions
server=$(find "$root" -type f -name llama-server -print)
test -x "$server"
git -C "$src" rev-parse HEAD > evidence/source.txt
go version > evidence/go.txt
free -b > evidence/memory.txt
df -B1 "$root" > evidence/disk.txt
(cd "$src" && go build -o "$root/brain" .)
"$server" -m "$root/weights.gguf" --host 127.0.0.1 --port 18080 --alias "$model" -ngl 0 -t "${CPU_THREADS:-4}" -c 2048 -np 1 --no-context-shift --cache-ram 0 > server.log 2>&1 &
pid=$!
cleanup() {
  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  tail -c 32768 server.log > evidence/server-tail.txt
}
trap cleanup EXIT
ready=0
for _ in $(seq 1 90); do
  kill -0 "$pid"
  if curl --noproxy '*' -fsS --max-time 1 http://127.0.0.1:18080/health >/dev/null; then ready=1; break; fi
  sleep 1
done
test "$ready" = 1
/usr/bin/time -v -o evidence/time.txt python3 -B "$src/qa/cpu/probe.py" "$root/brain" http://127.0.0.1:18080 "$model" "$root/evidence/probe"
