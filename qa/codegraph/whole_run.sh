#!/usr/bin/env bash
# One command for full build-selected function graph and independent verification.
set -euo pipefail
tool_dir="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "${1:?clean source checkout}" && pwd)"
out="$(realpath -m "${2:?new output directory}")"
shift 2
if (( $# > 1 )) || { (( $# == 1 )) && [[ "$1" != --wolfram ]]; }; then exit 2; fi
"$tool_dir/run.sh" "$root" "$out"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/whole.sql") | tee "$out/whole-report.txt"
python3 -B "$tool_dir/whole_verify.py" "$out/codegraph.duckdb" "$out/verification" "$@"
python3 -B "$tool_dir/lean_graph_verify.py" "$out/verification"
python3 -B "$tool_dir/algorithms.py" "$out/verification" "$out/algorithms" "$@"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/algorithms.sql") | tee "$out/algorithms-report.txt"
python3 -B "$tool_dir/effects.py" "$out/codegraph.duckdb" "$out/effects" "$@"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/effects.sql") | tee "$out/effects-report.txt"
(cd "$tool_dir/.." && ~/.elan/bin/lean EffectFixpoint.lean) | tee "$out/effects-lean.txt"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/sonar_rules.sql") | tee "$out/sonar-rules-report.txt"
# Versioned catalog snapshot is metadata, not a live rule refresh.
duckdb -bail "$out/codegraph.duckdb" -c "CREATE TABLE sonar_rule_catalog AS SELECT * FROM read_json_auto('$tool_dir/evidence/sonar-19/catalog.json'); SELECT status,count(*) AS rules,count(*) FILTER(WHERE active) AS active FROM sonar_rule_catalog GROUP BY status ORDER BY status;" | tee "$out/sonar-catalog-report.txt"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/obligations.sql") | tee "$out/obligations-report.txt"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/error_flow.sql") | tee "$out/error-flow-report.txt"
# Separate dependency-body analysis; bounded memory/elapsed time; no replacement of baseline CHA.
(cd "$tool_dir" && CODEGRAPH_FULL_DEPS=1 GOMEMLIMIT=1300MiB timeout 120s go run -mod=readonly . "$root" "$out/dependency-dispatch")
for f in functions.csv calls.csv instructions.csv defuse.csv; do cmp "$out/$f" "$out/dependency-dispatch/$f"; done
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/value_flow.sql") | tee "$out/value-flow-report.txt"
python3 -B "$tool_dir/value_verify.py" "$out/codegraph.duckdb" "$out/value-verification" "$@"
python3 -B "$tool_dir/lean_graph_verify.py" "$out/value-verification" --single
for f in provenance_nodes.csv provenance_edges.csv provenance_operands.csv; do cmp "$out/$f" "$out/dependency-dispatch/$f"; done
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/provenance.sql") | tee "$out/provenance-report.txt"
python3 -B "$tool_dir/provenance_verify.py" "$out/codegraph.duckdb" | tee "$out/provenance-verify.json"
python3 -B "$tool_dir/matched.py" "$out" "$out/matched"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/matched.sql") | tee "$out/matched-report.txt"
cmp "$out/memory_events.csv" "$out/dependency-dispatch/memory_events.csv"
python3 -B "$tool_dir/reaching.py" "$out" "$out/reaching"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/reaching.sql") | tee "$out/reaching-report.txt"
python3 -B "$tool_dir/matched.py" "$out" "$out/matched-memory" --extra-edges "$out/reaching/edges.csv"
cmp "$out/limit_arithmetic.csv" "$out/dependency-dispatch/limit_arithmetic.csv"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/limit_arithmetic.sql") | tee "$out/limit-arithmetic-report.txt"
cmp "$out/numeric_projection.jsonl" "$out/dependency-dispatch/numeric_projection.jsonl"
python3 -B "$tool_dir/intervals.py" "$out/numeric_projection.jsonl" "$out/intervals"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/intervals.sql") | tee "$out/intervals-report.txt"
(cd "$tool_dir/.." && ~/.elan/bin/lean SignedBounds.lean) | tee "$out/signed-bounds.txt"
python3 -B "$tool_dir/interval_flow.py" "$out" "$out/interval-flow"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/interval_flow.sql") | tee "$out/interval-flow-report.txt"
cmp "$out/field_projection.jsonl" "$out/dependency-dispatch/field_projection.jsonl"
python3 -B "$tool_dir/field_contracts.py" "$out" "$out/fields"
python3 -B "$tool_dir/interval_flow.py" "$out" "$out/interval-field-flow" --field-seeds "$out/fields/seeds.json"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/field_contracts.sql") | tee "$out/field-contracts-report.txt"
python3 -B "$tool_dir/arithmetic_witnesses.py" "$out/interval-field-flow/operations.csv" "$out/arithmetic-witnesses"
go run "$out/arithmetic-witnesses/replay.go" | tee "$out/arithmetic-replay.txt"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/arithmetic_witnesses.sql") | tee "$out/arithmetic-witnesses-report.txt"
python3 -B "$tool_dir/symbolic_paths.py" "$out/numeric_projection.jsonl" "$out/interval-field-flow/operations.csv" "$out/symbolic-paths"
python3 -B "$tool_dir/verify_symbolic_paths.py" "$out" "$out/symbolic-paths" | tee "$out/symbolic-verification.json"
(cd "$out" && duckdb -bail codegraph.duckdb < "$tool_dir/symbolic_paths.sql") | tee "$out/symbolic-paths-report.txt"
python3 -B "$tool_dir/loop_invariants.py" "$out" "$out/loop-invariants"
python3 -B "$tool_dir/verify_loop_invariants.py" "$out" "$out/loop-invariants" | tee "$out/loop-invariants-verify.json"
(cd "$tool_dir/.." && ~/.elan/bin/lean LoopBounds.lean) | tee "$out/loop-bounds.txt"
python3 -B "$tool_dir/relational_invariants.py" "$out" "$out/relational-invariants"
