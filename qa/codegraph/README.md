# Go SSA → DuckDB (research pilot)

Issue #8. Source: upstream e92b230059a62aaba5b2e549f13bf2eaafe543ad
via fork sync PR #6 head 75b882f26de949ff1fb3934642d3f25c2d2cf28d.
No production source changes. Derived data, not a proof oracle.

## Reproduce

Linux, Go 1.27.3, Python 3, DuckDB CLI v1.5.5, pinned x/tools v0.53.0
and gocyclo v0.6.0. Use a clean source checkout and a clean tooling checkout.
From the latter, run:

```sh
qa/codegraph/run.sh /path/to/clean/brain-cli /tmp/brain-graph-new
duckdb /tmp/brain-graph-new/codegraph.duckdb < qa/codegraph/cache_audit.sql
```

The output path must not exist and must be outside source. It holds CSV, DB,
coverage, exact source/tool revisions and query receipts. No DB service or
extension installation required. Recursive CTEs implement static graph traversal.
Do not commit regenerable binary/database files.

## Projection and evidence boundaries

Go build-selected packages (linux/amd64), source functions with bodies and
closures; compiler-generated wrappers and tests excluded. CFG per function;
typed static call sites, explicit indirect/interface/builtin/unmodeled classes;
intra-function SSA instruction operand links (def-use). These are not a complete
dynamic call graph, memory alias analysis, path-sensitive execution model, or
inter-process happens-before graph. Source positions can be absent (line 0).
A CFG edge or transitive static call path is not a proof of runtime reachability.
CRAP joins only by unambiguous source path + declaration line. Coverage is Go
statement coverage rounded to one decimal percent, not branch/path coverage.
Closures/unmatched coverage remain NULL, never converted to zero risk.
The scan checks graph endpoint integrity and metric-key uniqueness.

## Pilot results

- 9 packages, 247 functions including closures; 2,431 basic blocks;
  2,854 CFG edges; 15,775 SSA instructions; 15,654 def-use edges;
  2,274 call sites (928 local static, 981 external static, 287 builtin,
  50 interface, 28 indirect).
- 182 measured CRAP functions, 65 graph functions without a score.
  183 declaration keys joined uniquely; one lacks a coverage score.
- SQL integrity checks PASS. Negative control injected missing static target
  and failed with expected diagnostic.
- Cross-package instrumentation (`go test -race -coverpkg=./...`) gives 84.5%
  total statement coverage; default package-local run gives 82.1%.
  FetchModels 0% → 93.3%, writeCache 0% → 56.5%, StrictCompletion 0% → 100%:
  previous package-local CRAP inflated the apparent risk. Do not mix the
  measurement methods as a time-series change.
- With cross-package coverage, cfgSetValue CRAP 141.31; runCouncil 110.38;
  errorTypeForCode 72.00 (still 0%, six statically reached command roots);
  config.Load 55.89 (eight roots); SSE parser 43.15 (95.7% coverage).
- Graph path runModels → FetchModels → writeCache; readCache at line 38,
  ListModels at 45, writeCache at 51; atomic os.Rename at 114. Motivated
  independent cross-process cache test (#9).

## Independent defect reproduction

Build the actual unmodified source (`go build -o /tmp/brain-fixture .` in
source root), then from tool checkout:

```sh
python3 qa/codegraph/repro_cache.py /tmp/brain-fixture
```

Observed sequential control: 2 successful commands, 2 cache entries.
Parallel: 2 successful commands, 1 cache entry (exit 1, LOST_UPDATE).
The HTTP barrier guarantees both processes read the same old cache before
either receives its model list. All traffic loopback, temp cache/config.
This is a logical cross-process lost update, not a Go memory data race.
No production patch or upstream report in this pilot.

## Disposition

Useful small reproducible research projection; not adopted as a mandatory
CI gate or full static analyzer. Keep existing QA/metric history separate.
