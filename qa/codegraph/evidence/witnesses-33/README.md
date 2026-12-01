# Arithmetic counterexamples and executable boundaries (#33)
Exact upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Extractor/generator 1328e6bd2479ba9cb5ee52f222fff39a8bd894b7.
Run qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.
171 original arithmetic sites, 157 flagged, 166 extremal witnesses
(one per violated direction), 151 exact adjacent safe/unsafe pairs for
fixed-operand affine operations. 496 generated arithmetic cases:
166 extremal, 302 adjacent and 28 safe corner controls. All evaluated in
native Go and math/big; independently checked in DuckDB using HUGEINT.
Exhaustive signed 3-bit interval rectangles and all affine subintervals,
plus signed 4-bit constants, passed. These are exact over the interval
rectangle only, not proofs of path feasibility or 157 application bugs.
No SMT dependency: add/sub/mul extrema and one-variable affine constraints
are solved directly. General correlated operands, heap and path constraints
remain unsupported. Application adapters are manually reviewed, with
automatically computed values selected by function, line, operation,
width and fixed operand; missing/ambiguous sites fail closed. No general
automatic synthesis of CLI inputs or arbitrary Go paths.
Generate application fixtures:
python3 -B qa/codegraph/generate_boundary_tests.py OUTPUT/arithmetic-witnesses/boundaries.csv qa/codegraph/fixtures NEW_FIXTURE_DIR
Copy generated cmd and internal/app Go files into disposable exact source.
Run go test -race ./cmd ./internal/app -run
'^TestResearch(DurationBoundary|CacheTTLBoundary|GeneratedBackoff|GeneratedVersion)$' -count=1 -v.
Expected failing witnesses on the pinned source: 3 previously reported
duration conversion manifestations (timeout, Retry-After seconds, TTL),
plus 2 newly reproduced boundaries:
- backoff: addition of 100ms to 9223372036754775808ns wraps, so a 5s
  deadline admits a delay that should be refused; adjacent lower control
  rejects. This is a budget-check contract violation, NOT observed extra
  network requests or an unlimited wait. Separate arithmetic operation
  from seconds-to-duration conversion.
- cmpVersion: decimal component 9223372036854775808 wraps negative.
  Adjacent lower tag is classified as newer than 1.0.0, upper tag as older;
  actual update --check reports no update. No installer invoked. Extreme
  synthetic release tag, not a practical frequency or security claim.
Additional direct HTTP-date fixture retry_date_margin_test.go.txt:
ordinary future date rejected, year-9999 date saturates at MaxInt64 and
bypasses backoff budget check. Uses real RetryAfter parser and backoff,
no HTTP requests or waiting. decide's similar addition is a candidate,
not tested here.
37 Python tests, Go test/vet, full existing graph/Lean/Wolfram/race replay
passed. Five witness artifacts and generated application adapters matched
byte-for-byte. The generated replay program is saved with .txt suffix to
avoid changing build-selected source packages. Logs include intentional
regression-test failures. No paid inference or production changes.
