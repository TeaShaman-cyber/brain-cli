# External engines baseline (#37, implements P1 of #36)

Exact unchanged production source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Our comparison graph: #35, extractor d3e78b9665243d5a704b66acdb0abc694f877d4b,
archived evidence b85fe286c45c80f15224178b8b527ecda4336bcf.
Graph inputs hash list is relative to the output of whole_run.sh.

## Execution

* First hosted run 46708292625, experiment 8c04e3bfd8b7d1ce9fccc2b85c94648f89b28816:
  CodeQL PASS, original GoProve source analysis crashed in x/tools SSA builder.
* Separate local GoProve compatibility arm: exact external source 503c984e3e8f9bf75fd7bf6ebe6dca47ee68395b,
  Go 1.27.3, x/tools v0.42.0 -> v0.53.0, transitive x/mod and x/sync updated;
  dependency.patch and build provenance archived. No algorithm modifications.
  Existing analysis and loader package tests PASS. Full source analysis completes.
* Second hosted run 46709217399, experiment 66d896d433cf76f9d5450c835b700f6a072dad42:
  CodeQL and GoProve compatibility job PASS. GoProve exit1 is findings, distinguished
  from crash/timeout by the summary and exit receipts. This is not a no-findings CI gate.

CodeQL CLI 2.27.6; verified SHA256 of pinned full bundle; Go packs go-all 9.0.1
and go-queries 1.6.16. Hosted Linux, build-mode manual go build ./...
(application scope, not Go test files). No code-scanning upload.
Reproduce via .github/workflows/external-engines.yml or run.sh with a fresh
RUNNER_TEMP and pinned checkout, original run at 8c04e3b, expanded at 66d896d.
See raw manifests, times, binary module metadata and SARIF in first/second.

## Comparison

Selected typed calls: 147/147 multiset match (source-relative path, line,
qualified callee; not column-level or whole call graph equivalence).
Bounded-reader direct SSA operand pairs vs CodeQL localFlow: 3/3 exact.
Fixture includes direct and alias reader, unbounded negative control.
Directly discarded error slots in selected fmt/read calls: 116/116 exact;
115 fmt calls and one io.ReadAll diagnostic read. This is not 116 bugs:
output observation at runContext and diagnostic-only truncation matter.
Default Go code scanning suite executed successfully, 0 findings;
34 SARIF rule descriptors include diagnostics and metrics, not necessarily
34 substantive checks. This suite is not our functional verification.

Duration census: 13 runtime SSA multiplications by 1e9 match CodeQL's
26 source-level time.Second multiplications; remaining 13 are literal
constant expressions, independently inspected in constant-fold-source.txt.
17 CodeQL local flow rows to selected consumers/returns, including
runAsk timeout, cache TTL and RetryAfter return; no arithmetic range,
path-feasibility or actual bug proof claimed. Fixture controls check
ignored vs returned errors, ordinary multiply exclusion, and flow via
local variable. Compare script verifies source revisions and identity,
not just counts; test_compare.py red/green tests passed.

GoProve original fixture: nil definite and division possible, no int64
overflow report. Pinned bounds.go returns covered=false for int64;
ordinary int is not in the supported overflow type switch either.
Compatibility fixture: 2 bugs (nil and definite int8 wrap) and 3 warnings
(divide, possible int8 wrap, and guarded SafeAdd8 false positive).
Native fixture tests confirm the signed wrap and guards. Both compatibility
full-source runs report 0 bugs, 264 warnings (259 nil, 2 division,
3 other arithmetic/conversion in local run). No new application defect
confirmed. Source inspection of seatOrder's divide warnings shows its
production callers check at least two seats; not a global proof.
Do not infer safety from silence, or call warning counts bug counts.

No paid model calls, permanent service, production change or upstream report.
CodeQL terms: public repo CLI use, https://docs.github.com/en/code-security/concepts/code-scanning/codeql/codeql-cli .
GoProve external MIT source, read only. No change published to that project.
The dependency compatibility change is a research-only adaptation, not upstream release.
