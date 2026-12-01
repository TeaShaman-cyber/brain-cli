#!/usr/bin/env bash
# Build an isolated, disposable analysis snapshot; never modify production source.
set -euo pipefail
tool_dir="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "${1:?source repo}" && pwd)"
out="$(realpath -m "${2:?new output directory}")"
test ! -e "$out"
case "$out/" in "$root/"*) echo "output must be outside source repo" >&2; exit 2;; esac
test -z "$(git -C "$root" status --porcelain --untracked-files=all)"
test -z "$(git -C "$tool_dir" status --porcelain --untracked-files=all)"
mkdir "$out"
{
  printf "source_commit="; git -C "$root" rev-parse HEAD
  printf "extractor_commit="; git -C "$tool_dir" rev-parse HEAD
  go version
  duckdb --version
  go env GOOS GOARCH
  git -C "$root" rev-parse HEAD^{tree}
} > "$out/provenance.txt"
(cd "$tool_dir" && CODEGRAPH_FULL_DEPS=0 go run -mod=readonly . "$root" "$out")
(cd "$root" && go test -race -coverpkg=./... -coverprofile="$out/coverage.out" ./... && python3 "$tool_dir/../crap.py" "$out/coverage.out" "$out/crap.csv") | tee "$out/coverage.log"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/analyze.sql") | tee "$out/report.txt"
