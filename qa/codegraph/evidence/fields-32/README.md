# Numeric field contracts (#32)
Source upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3; extractor eea2f9034b7cfe1255bd3b20b6f47111a66a16db.
Replay: qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.
Direct struct allocation and field index identities, normal CFG with guarded
normalizations and exact trailing-error-slot success import. One-level
contracts only, derived without imports before use. Unknown pointer escape
excludes the entire root. Read-only closure capture admitted only after
recursive use checks on the bound free variables, not a general closure
or concurrency proof. Reread-based guarded overrides require same address
path and side-effect-free windows. YAML pointer write is an explicit
synchronous model assumption (no retained alias/concurrent writes);
calls invalidate this root. Normal-entry model only; no heap alias,
reflection, dynamic dispatch or general exceptional-flow proof.
Four conditional config.Load field contracts, 18/47 normal visited field
loads narrowed, including compare/council. Timeout, input limit and TTL
positive; retry count nonnegative. 8/171 arithmetic sites have tighter
operands, 157 may-wrap flags remain, positive selected sinks 13->14.
Full-width upper bounds remain. Do not equate 157 flags with 157 defects.
14/14 actual config controls pass (YAML and BRAIN_TIMEOUT, including
signed extremes). Cache TTL witness uses actual local gateway:
60s and 9223372036s each make one request for two calls; 9223372037s
makes two, second from_cache=false. Same duration-wrap root cause as
upstream #10, not a separate defect family; no practical frequency claim.
Reproduce by copying fixtures/config_field_bounds_test.go.txt into
internal/config/research_config_field_bounds_test.go and
fixtures/cache_ttl_boundary_test.go.txt into cmd/research_cache_ttl_boundary_test.go
on disposable exact upstream. Run go test -race ./internal/config -run
'^TestResearchConfigFieldBounds$' -count=1 -v (PASS), and go test -race ./cmd
-run '^TestResearchCacheTTLBoundary$' -count=1 -v (expected FAIL for extreme TTL).
30 Python tests, Go test/vet, full clean replay including existing race,
coverage, Wolfram and Lean checks passed. DuckDB checks exact coordinates,
field/return identities, arithmetic and operation/sink scope. Ten new
projection/output artifacts match prior extraction byte-for-byte; this
is reproducibility and bounded model evidence, not a formal Go proof.
No production change or paid inference. PR #6 still held for earlier
HTTP status regression.
