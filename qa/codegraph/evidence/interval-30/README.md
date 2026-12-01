# Rebuild and signed interval analysis (#30)

Source: upstream main 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3
(native Linux amd64, Go 1.27.3). Old contrast: 75b882f26de949ff1fb3934642d3f25c2d2cf28d.
Extractor/whole_run at f1dc479efa8f76fb020e156f9bbad7f059da520e.
Run qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.

The same current source was rebuilt twice. Numeric projection, interval rows,
function/instruction/provenance tables, matched and reaching summaries match
byte-for-byte. Existing Python/DuckDB/Wolfram graph checks and Lean checker
certificates pass. 28 Python tests and extractor Go test/vet pass.
The interval layer uses signed integer types, add/sub/mul, signed conversion,
phi joins and len. Other values receive full signed type range. Branch
constraints are direct comparisons to constants, on normal acyclic CFGs
only (edge dominance plus phi incoming edge); cyclic CFGs use conservative
recursive hulls. No heap/field, external-call, relational or interprocedural
range analysis; no exceptional CFG proof. Native word width only. No
feasibility claim for abstract may-wrap. Of 171 reported arithmetic sites,
167 have a possible overflow in this coarse abstraction; NOT 167 bugs.
Independent HUGEINT DuckDB checks match every Python arithmetic endpoint
and overflow flag. Exhaustive signed 3-bit interval controls cover all
pairs of intervals for add/sub/mul. Lean proves an abstract wrap/guard
range property and exact boundary identities, not Go refinement.

Old three runtime LimitReader arguments admit full int64 range; current
central ReadAllLimited gives [1, MaxInt64], including wrapped max case.
The unchanged diagnostic and image input constant reads are separate.
Signed duration seconds multiplied by 1e9 crosses int64 at 9223372037.
Two actual loopback failures: timeout 5 and 9223372036 succeed with one
request; 9223372037 produces exit4 before any request. Retry-After
9223372036 on first 429 yields exit4 and one request; +1 yields a second
request after default backoff and exit0. Extreme values, not typical use.
A separate Codex review finding for sync PR #6 is independently reproduced:
models and decide, 401/429, ordinary body correct exit2/3; 1 MiB+1 body
exit5. decide repeats 401 three times instead of one. No draw status
test here; don't claim it was executed.
Copy duration_boundary_test.go.txt and oversized_status_test.go.txt to
cmd/research_<filename without .txt> on disposable exact upstream and run
go test -race ./cmd -run '^TestResearch(DurationBoundary|OversizedHTTPStatus)$' -count=1 -v.
Expected failing regression witnesses, all controls pass. No external
HTTP, paid inference, production changes, or full safety claim.
Historical snapshots and fork sync branch unchanged; new graph is exact
upstream, not a claim that PR #6 was merged.
