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

## Interprocedural state pilot: DuckDB + Wolfram (#10)

Use the snapshot built above for the exact source and extractor revisions in
`evidence/cache-interproc/provenance.txt`:

```sh
python3 qa/codegraph/interproc.py /tmp/brain-graph-new/codegraph.duckdb /tmp/brain-slice-new
python3 qa/codegraph/wolfram_verify.py /tmp/brain-slice-new/slice.json /tmp/brain-wolfram-new
(cd qa/codegraph/evidence/cache-interproc && sha256sum -c SHA256SUMS)
cmp /tmp/brain-slice-new/slice.json qa/codegraph/evidence/cache-interproc/slice.json
```

The second command uses the existing governed exe.dev MCPorter launcher for
Wolfram Language, not a local Wolfram kernel. It transmits only a public-code
derived integer graph, selected vertex indices and a synthetic state model.
It compares the independent Wolfram output with the Python oracle and fails
if graph counts, any graph answer or any schedule outcome disagrees.

The slice contains 160 instruction vertices and 174 edges across FetchModels,
readCache, ListModels and writeCache. Three unique static call sites are
expanded to callee entry and matched normal returns. Other calls remain
opaque; exceptional returns, memory aliasing, branch feasibility, dynamic
dispatch and general interprocedural dataflow are not modeled.

Eight structural reachability checks agree (including three vertex-deletion
tests): snapshot read, remote fetch, and map update each dominate the
modeled rename site on the expanded normal-flow graph. This is not a proof
that every runtime path is feasible. Source inspection connects these
operations to the shared cache snapshot; the actual cross-process fixture
in #9 independently demonstrates the lost update.

Two abstract processes each perform read, fetch, commit in order, with
initially empty cache, distinct keys and successful writes. All 20 possible
interleavings were independently enumerated in Python and Wolfram:
- snapshot replacement: 2 preserve both keys, 18 lose one;
- atomic merge with the current state: all 20 preserve both keys.

All 20 schedule/outcome triples agree exactly, not just totals. This is an
exhaustive result within the model, not an estimate of incident probability.
Atomic merge is a proposed semantic invariant, not an implemented fix; a
non-atomic reread/merge/rename sequence would not establish it.

A clean-checkout replay of the exact source and original extractor yielded
byte-identical slice.json. The small evidence files and Wolfram receipt are
versioned; the generated DuckDB and temporary worktrees are not committed.

## Lean proof layer (#11)

Run `python3 qa/codegraph/lean_verify.py` from the tooling checkout (pinned
Lean v4.28.0). It kernel-checks CacheState.lean, then compares every computed
schedule row to the versioned Python and Wolfram results from #10.

The general map model proves that a commit sets its own value, preserves
every other key, commutes with a distinct-key commit, and preserves a
committed value across any finite sequence of writes to other keys. A
separate theorem contrasts replacement of a stale snapshot with atomic
update of current state. The finite two-process model proves completeness
of the schedule generator (length six, three A operations), 20 schedules,
18 lost updates for stale replacement, preservation for all 20 atomic
merges, and the barrier/sequential controls. This model assumes successful
commits, distinct keys, and no eviction. No Go implementation or filesystem
synchronization is proved. The two abstractions are not a mechanically
verified refinement of SSA.

All 20 rows agree exactly across Lean, Python and Wolfram. The Lean source
contains no sorry; printed dependencies are standard Lean axioms. A negative
control changes A's merge to use its stale snapshot; Lean rejects the
all-schedules preservation theorem. Evidence in evidence/cache-lean.

## Whole build-selected application graph (#13)

From a clean tooling checkout and a clean source checkout:

```sh
qa/codegraph/whole_run.sh /path/to/brain-cli /tmp/new-whole-graph --wolfram
```

Omit --wolfram for local SQL/Python/Lean verification (reported NOT_RUN).
The existing run.sh extracts SSA and cross-package coverage; whole.sql
loads dynamic candidates, callsite-specific boundary records, normal
continuations and return sites, and computes all-pairs function reachability
for the static graph and the graph augmented with local CHA candidates.
The output includes source/function identities, source-coverage audit, full
DuckDB, per-root reachability certificates, CRAP/fan-in/command-reach overlay,
and explicit provenance. The two graph layers are never silently conflated.

The AST census compares every source function declaration/literal with
a body to the SSA projection; missing source-function syntax fails closed.
Build tags/GOOS/GOARCH, compiler-synthesized init/wrappers, dependency
implementations, tests, and non-Go assets are outside this scope. In particular,
package-global initialization effects and reflection are not modeled.
CHA is limited to the loaded SSA universe and is deliberately imprecise:
external callbacks and other indirect targets are not exhaustively resolved.
Possible edges are candidates, not observed calls. The callsite records
identify static arguments, parameters, normal return values and return
locations; they are not a complete interprocedural points-to, memory or
exception analysis. Go/defer callsites are distinguished; no invented
synchronous returns. Do not flatten matched_returns to a context-free
execution graph. No global proof of runtime path feasibility or program state.

Wolfram independently computes all function reachability rows and SCC
partitions for both graph layers; SHA256 of canonical rows, individual counts,
and SCC membership must agree exactly with DuckDB/Python. Only integer graph
edges are sent through governed MCPorter. Lean's GraphCertificate.lean proves
the certificate checker exact for arbitrary finite edge lists: successor
closure provides completeness and ordered edge witnesses provide soundness.
The whole graph's certificates are evaluated via Lean --run (not individual
kernel decide proofs); small positive/negative controls and generic theorem
are kernel checked. An initial all-root kernel decide run exceeded 65s,
so this computational route is explicit. No generated full-program Lean proof.

## Corpus-guided graph algorithms (#14)

Repo Search evidence mode (Turso catalog
46520e15ed5e97636f3730c2ac2e95402b100676b6a026fdba4452bf4e29ff9d,
42 corpora) found relevant CLRS-Lean references at commit
9352a92ba9b1d44ad1349f9e57ac31c858ec81b8:
- Section_20_2_BFS.lean: Graph.bfs, bfsStateWithCost_cost_le.
- Section_20_5_Strongly_Connected_Components.lean: Graph.IsSCC,
  kosaraju_initial_scc_invariant, kosaraju_order_contains_vertices.
- Section_20_4_Topological_Sort.lean: Graph.dfs_finish_time_decreases_on_dag_edge.
- Section_23_2_Floyd_Warshall.lean: WeightedGraph.fwStep.

These are lexical source references, not verified imports; the CLRS
redistribution license is unresolved (Repo Search Lab #268).
The implementation is independent, not copied from the corpus. No external
Lean dependencies or license-unverified code added. The generic graph
certificate from #13 establishes reachability, not shortest path minimality.

The whole_run pipeline now independently computes unweighted shortest
paths with BFS and Floyd-Warshall, validates predecessor and edge-distance
inequalities, computes SCCs by Kosaraju and verifies condensation topological
order. Optional Wolfram GraphDistanceMatrix independently hashes each full
distance matrix. Derived distances, SCC membership and condensation are
queryable in the same DuckDB snapshot. Distances count call-graph edges,
not runtime steps or latency. -1 means unreachable in the chosen graph only.

On the exact #13 graph (247 vertices), all 61,009 pairs in each layer
match between BFS/Floyd-Warshall/Wolfram. Static max finite distance 7,
possible 8. The only multi-vertex possible SCC contains five signal-handling
closures in ask/compare/decide/draw/update. Source review confirms their
indirect calls are to context cancellation functions, not to one another:
CHA's same-signature candidates explain this overapproximation. No actual
runtime recursion established. This motivates closure/value-flow refinement
rather than a bug report. No production changes.

## Whole-graph finite effect fixpoint (#15)

The existing one-command whole_run pipeline now adds effects.py/effects.sql.
Run it on a clean tooling checkout and clean source checkout; --wolfram
enables independent Wolfram FixedPoint verification, as for the prior graph
layers. All state facts have source-callsite witnesses in DuckDB.

Repo Search evidence-mode retrieval of the fixing-the-fixpoint corpus
(commit 1375dbbb16607aaa3b4ae6fdf831b423d3e62902, catalog
46520e15ed5e97636f3730c2ac2e95402b100676b6a026fdba4452bf4e29ff9d)
returned DBSP.Practical.Expressiveness.funcIterStream_add_fixpoint and
DBSP/Convergence/FPDetector.lean StFP1, plus recursive stabilization
evidence in DBSP/ZSets/Recursive.lean. These are conceptual references to
iteration/convergence, not imported or mechanically applied DBSP theorems.
No external source copied or new dependency.

The finite domain is a powerset of 14 labels, seeded by exact API names
and opaque/unresolved call boundaries. Worklist union propagates from callee
to caller, separately for static and CHA candidate graphs. DuckDB checks
both a join to prior reachability and an independent recursive CTE from
seeds; Wolfram iterates a synchronous transfer to FixedPoint and compares
every integer bitmask. Lean EffectFixpoint.lean kernel-proves monotonicity,
fixedness and leastness for the inductively generated facts, without axioms.
These are mathematical properties of the abstraction, not a proof of
runtime effects or of the Python/Go implementation.

14 label vocabulary; 286 distinct direct (function,effect) seeds, 1075
callsite/label records (not necessarily distinct callsites). Static 566
facts, 138 worklist updates; possible 599 facts, 164 updates. All three
computational routes agree. Absence of a label is NOT proof of absence of
a runtime effect: external calls are opaque or have narrowly annotated
effects; no full API summaries, alias analysis, path feasibility or temporal
ordering. Error inspection/construction is not equivalent to error handling.
No purity claims; unresolved calls remain explicitly labeled even with CHA
candidates. This is a may-summary layer, not a full abstract interpreter.

Effect candidate query: file metadata + write + rename, joined with CRAP.
Source inspection of saveImage (CRAP 11.95) revealed exhausted name slots can
leave lastErr nil, returning an empty path; runDraw converts it to cwd and
reports success. The separate failing regression in
fixtures/draw_exhaustion_test.go.txt is not installed in production tests.
To reproduce, copy it into cmd/research_draw_exhaustion_test.go in a disposable
checkout of source 75b882f and run:
```sh
go test ./cmd -run '^TestDrawOpenAIJSONContract$' -count=1 -v
go test ./cmd -run '^TestResearchDrawExhaustedNames$' -count=1 -v
```
Control passes, regression fails with FALSE_SAVE_SUCCESS exit=0 on the
unmodified source. Synthetic high-collision case using the existing loopback
gateway and isolated dirs; no real inference or production changes.

## Sonar rule-inspired graph queries (#17)

Source: live SonarCloud API /api/rules/show, organization teashaman-cyber.
96 Go rules available; 52 active in Sonar way core for this project.
Selected S8261 (existence check then non-atomic creation), S8208 (HTTP body
closure), S5445 (unsafe temporary file creation); all active. Metadata and
profile evidence in evidence/sonar-17. These SQL views are independent
research adaptations, not ports of proprietary analyzer implementations or
claims of identical rule semantics.

- S8261-inspired: os.Stat path and os.Rename destination share an SSA
  instruction definition; a CFG path connects the calls. This extends
  the existence-check principle to publication via rename. Does not
  establish feasibility, synchronization absence, or alias equality
  for separately computed paths. Static ancestor join exposes impact
  across callers, not interprocedural alias analysis.
- S8208-inspired: trace HTTP Client.Do response tuple slot 0 to Body field,
  load and specific Close receiver. Distinguishes direct and deferred
  closure. A matched Close is evidence, NOT proof all success paths close,
  and unmatched is review only (helpers/aliases may be unmodeled).
- S5445-inspired: typed WriteFile first operand comes from SSA string
  concatenation of a literal .tmp suffix. Review predictable temp paths;
  not a claim of exploitability. Unique CreateTemp is outside this pattern.

All rules use existing SSA/call/def-use/CFG tables. The actual Go fixture
test covers 7 source functions, including an unrelated path, a different
response body, and unique temp allocation. Run:
    cd qa/codegraph && python3 -B -m unittest test_sonar_rules

Real pinned source: 3 Stat->Rename candidates (2 rollback paths in
runUpdate requiring separate context review; 1 saveImage); 7/7 direct
HTTP Do calls match Close on the returned body; 2 fixed suffix writes
(saveImage, config.Save). Five HTTP closings are deferred, two explicit.
No leak established. No security exploit claimed for temp paths.
saveImage parallel test on unmodified source: three runs x 24 saves,
all return success; mismatches 3,1,2 and duplicate paths 0,1,1;
sequential controls clean. See #18; different from exhaustion #16.
Fixture uses synthetic byte payloads, private directories, no model calls.

The previous Sonar main analysis was on 2ddcdbb, not the current source
75b882f. Its two S4036 findings are historical comparison only; cannot
infer current Sonar false negatives. No quality profile changes made.
No production edits or upstream publication.

## Complete Go rule inventory (#19)

Live SonarCloud catalog snapshot (2026-12-01), 96 Go rules, 52 active
in Sonar way core. All descriptions retrieved; reviewed primary semantic
requirements independently of proprietary analyzer implementations.
sonar_catalog.py checks exact ID coverage, duplicates and active membership.
The versioned catalog contains titles, rule IDs, active state, classification,
description hashes and adaptation status, not redistributed descriptions.
Its eight categories are research judgments, not Sonar's classification.
39 source/AST, 9 structural equivalence, 10 typed API, 4 resource protocol,
5 concurrency/filesystem, 14 security context, 10 crypto policy, 5 literal/config.
Five bounded adaptations; 91 NOT_IMPLEMENTED. A missing candidate is not
a passing implementation of the corresponding official rule. The snapshot
is loaded as sonar_rule_catalog in DuckDB; no automatic live profile changes.

S8188: exact cancellation tuple slot, direct call/defer or bounded same-block
store/load through the same SSA allocation, excluding intervening direct
stores. Not a full alias/escape proof. Original direct-only query matched
one of seven sites, then source inspection and controls established the
additional memory pattern. Refined result: six defer matches, one explicit
cancel in probeChain. No established leak; literal defer rule and explicit
cancellation evidence are distinct. S8206: exact reflect.Value.InterfaceData
typed call; no candidates in selected build, positive fixture detects it.
14-function integration fixture verifies matched and unmatched resources,
captured cancellation, explicit cancellation, deprecated and unrelated APIs.

Priority for later work: typed AST/token projection for source-only rules;
path-sensitive resource obligations and interprocedural value-flow for
semantic rules; explicit source/sink/trust policies for security. Do not
force lexical checks into SSA, where comments and syntax are lost.

## Normal-CFG resource obligations and discarded read errors (#20)

S8208 extension: use the exact HTTP Do error tuple slot and a same-block
nil comparison to identify the successful successor. Traverse instruction
CFG with a pending resource obligation, stopping at the response-specific
Close call or deferred registration previously matched by def-use. Flag
return, explicit panic, or re-entry to the same request before a match.
A missing/ambiguous success branch remains UNKNOWN. This does not cover
implicit panic/exception edges, ownership transfer, aliases, unbounded
resource accumulation through defer in loops, or feasibility of branches.
NO_BYPASS_IN_CFG is a structural result under these assumptions, not a
general proof of resource safety. All 7 modeled production Do sites have
no bypass in this CFG. New positive/negative controls use actual Go SSA,
including a conditional early return despite the existence of a Close.

An independent rule checks for io.ReadAll tuple error slots with zero
SSA instruction uses. This is not an official Sonar rule port and does
not prove a defect by itself. Two candidates out of ten direct ReadAll
sites: gateway.ChatCompletionStream (non-2xx error-body diagnostic,
status still returned; no separate defect established) and
cmd.fetchLatestTag at update.go:304. The latter discards an unexpected EOF
even for HTTP 200, accepts the syntactically complete JSON prefix and
reports successful version lookup.

Fixture update_read_error_test.go.txt reuses the existing upstream update
test environment. Exact upstream e92b230, local HTTP server sends identical
JSON in both cases; only advertised Content-Length differs. Independent
HTTP read confirms nil vs unexpected EOF. Normal update --check passes;
truncated --check returns exit 0 and latest v9.9.9 in two trials.
No installer runs or external HTTP, no real token used. The fixture
should be copied into a disposable checkout's cmd/ with .go suffix:
    go test ./cmd -run '^TestResearchUpdateReadError$' -count=2 -v
The upstream code is unchanged. This establishes transport-error
suppression, not an incorrect version value or an unsafe installation.

## Typed error result flow (#21)

The exporter now records every exact built-in error result slot on ordinary
SSA calls, including tuple extraction, and direct return forwarding links.
USED means at least one non-debug SSA use, not correct handling; RETURNED
means at least one direct return, not all-path propagation; UNUSED means
no direct use observed. Typed concrete error implementations, deferred/go
calls, wrappers, alias/heap flows and unresolved dynamic targets are not
fully tracked. SQL follows static function/return-slot summaries to find
potential discard chains; this is context-insensitive and not a feasibility
proof. A multihop Go fixture checks direct, unused, checked, and forwarded
results. Null indirect callee identities are preserved in endpoint checks.

On exact source: 458 error slots (191 USED, 164 UNUSED, 103 RETURNED),
105 direct return links, 136 transitive summary relations, 3 origin/discard
pairs at two sites (config.Path and resolvedExePath). Those sites alone
do not establish defects: config.Path is called after successful Save,
resolvedExePath controls cleanup. Many unused results are diagnostic
or infallible buffer writes. No bulk bug count claimed.

A separate audit of unused fmt output errors identified false-success
stdout failures on real CLI, source e92b230. Build the production binary and
run fixtures/stdout_failure.py BINARY on Linux: dry-run, JSON, and text
all return exit 0 with /dev/full (ENOSPC) despite failure to deliver output.
Normal controls pass. Four requests total to a local synthetic SSE server,
no paid inference. This is a delivery failure, not model failure. The
fixture returns nonzero on the observed defect; not a mandatory CI gate.

## Variable-type dispatch refinement (#24)

Use the existing pinned x/tools v0.53.0 VTA algorithm, not a bespoke
points-to implementation. The exporter keeps CHA (signature/type-based
candidates) and VTA (type/function-value propagation) separately.
Default scope loads application bodies; CODEGRAPH_FULL_DEPS=1 uses
LoadAllSyntax and ssautil.AllPackages in an independent run. The whole_run
pipeline now does both, using a separate dependency-dispatch directory,
soft Go heap limit and timeout for the larger projection. It checks byte
identity of application functions/calls/instructions/def-use across scopes.
A failure in the dependency projection fails the full run, not a silent
fallback to an incomplete graph.

DuckDB dispatch_audit retains every dynamic site including zero candidates;
dispatch_candidates holds all four layers. VTA edges must be a subset of
their own initial CHA at the exact callsite; static reachability preserved.
refined_edges/refined_reach project dependency-body VTA onto application
functions only, not through arbitrary dependency internals. Independent
Python/Wolfram all-pairs closure and Lean reachability certificates verify
the graph computations, NOT semantic soundness of the underlying analyzer.
CHA and previous rules are retained; VTA is an additional advisory layer.
The loaded universe, reflection, unsafe, assembly, native callbacks and
test/build/platform coverage constrain the analysis. Zero targets is
UNRESOLVED, never a proof of impossibility. Not a general object-level
alias, memory ordering or context-sensitive analysis.

Actual fixture tests higher-order parameters, interface receiver types,
closure captures and external cancellation. On the pinned production
tree, application-body CHA/VTA 970/46 candidates, 25/55 unresolved sites;
dependency-body CHA/VTA 18526/607, 0/1 unresolved, 545/67 local candidates.
The one remaining unresolved dependency-body VTA site is IsTimeout's
(net.Error).Timeout after errors.As; opaque/reflection-sensitive, no
runtime impossibility asserted. The prior five-closure cancellation SCC
disappears from the refined local graph; real context cancel closures now
appear as external candidates. 247 vertices, 512 unique local edges,
2097 reachable pairs and 247 singleton SCCs. These are candidate-graph
properties, not runtime recursion proof. No production changes.

## Slot-specific explicit provenance (#25)

Export typed value nodes for application SSA instructions, parameters, free
variables, individual result slots and occurrence-scoped constants/opaque
origins. Edges cover selected computations, conversions, phi, field values,
direct static call arguments/returns and lexical capture bindings. A tuple
extract uses the exact call-result slot, not the entire tuple. Callsite
identity is stored; the raw interprocedural graph is context-insensitive
and must not be interpreted as matched call/return paths. Dynamic calls,
heap stores/loads, general aliasing, opaque API behavior and many operations
are not modeled. No absence-of-flow or security proof. VTA remains separate.

The bounded reader audit joins the exact ReadAll argument to its LimitReader
call and follows the byte result locally (no cross-call traversal) to return
slots, len uses and json.Unmarshal arguments. Python BFS checks SQL recursion.
A len use is not itself proof of a correct guard. Source inspection separates
intentional diagnostic truncation and cap+1 input guards from accepted
truncated responses. The real CLI fixture bounded_response.py uses only
loopback HTTP. It sends small valid controls, a valid models JSON prefix
padded to 1 MiB followed by invalid syntax, and a PNG with a valid ancillary
chunk/CRC and IEND totaling 128 MiB+1. Original accepts invalid JSON prefix
and saves a 128 MiB PNG missing final byte of IEND, reporting exit0 in both.
Expected policy: reject incomplete/oversized full payloads or process them
completely; do not silently accept prefixes. Diagnostic excerpts are distinct.
No live provider, production edits, real credentials or paid inference.

The initial projection missed compiler-generated return cells in functions
with defer. The refined projection adds last-store-to-load edges within
the same basic block only, for non-heap Alloc nodes whose uses are all
direct loads/stores or debug references. The deferred-return fixture
failed before this change and passes afterward. This is not a general
reaching-definitions or heap analysis. The audit now identifies direct
return flow in the draw download/post, decide post and readTextFile
functions. The readTextFile path is guarded, so the mere existence of
a return flow is not a defect.

## Matched callsite provenance summaries (#26)

Use a finite least fixed point of parameter-to-return-slot relations over
the existing explicit provenance edges. Only matching static callsites
compose arguments with return slots. Each derived shortcut stays in the
caller. Preserve the raw context-insensitive graph for comparison, but do
not use its arbitrary unmatched returns as evidence of feasible flow.
Capture, dynamic calls, arbitrary heap edges, opaque API behavior and
implicit control dependence are excluded from this particular model.
The algorithm handles recursive summary saturation; the independent
explicit stack enumerator has a finite state budget and fails rather than
claiming completeness if exhausted. Current static application call graph
is acyclic.

Tests cover distinct callsites and result slots, nested actual Go calls,
recursive summary saturation and absence of invented opaque transfer.
Python independently compares the summary and argument/result pairs with
a push/pop traversal; DuckDB independently reconstructs shortcut joins
and closure. 395 parameters, 12 nonempty parameter-return relations,
647 matched shortcuts; 7227 flat versus 689 matched same-function
argument-origin/result pairs. 6538 flat-only pairs are rejected by this
restricted model, not proven impossible in the full program.
The small number of summaries reflects incomplete memory/API modeling,
not absence of other dependencies.

Additional bounded-read audit on exact upstream e92b230: real command
harness with local servers, decide and update --check each accept
1 MiB valid JSON and incorrectly accept a 1 MiB+1 malformed JSON payload.
Small and exact-cap controls pass. Fixture
fixtures/bounded_decide_update_test.go.txt; copy to a disposable upstream
checkout cmd/research_bounded_decide_update_test.go and run
go test ./cmd -run '^TestResearchBoundedDecideUpdate$' -count=1 -v.
Expected failing regression for unmodified source. This extends #6, not
a new root cause; no installer, external HTTP, real tokens or paid calls.

## Reaching definitions for local cells (#27)

The exporter records allocation/reset, direct store, and load events for
the existing nonheap, nonescaping Alloc scope. The previous provenance
projection is unchanged. Normal-CFG dataflow starts at block zero,
merges predecessor states with union and strongly kills earlier
definitions on each store or allocation. Loop backedges are iterated
to saturation. No exceptional recover entry, escaped cells, field or
array aliasing, implicit flow or path-feasibility claim. Initialization
is a definition event; no invented SSA value origin for zero.

The independent relational algorithm walks forward from each reachable
definition, stopping at a redefinition of the same cell. DuckDB checks
all definition/load pairs and derived value edges, with endpoint checks.
The load audit explicitly marks non-normal entry and missing definitions.
Synthetic controls cover overwrite, merge, loop, reallocation, unreachable
blocks and invalid coordinates; actual Go fixture covers local return
cells and exclusion of escaping cells. The pipeline computes additional
matched summaries using the derived edges while keeping baseline tables.

Pinned source: 20 cells, 314 events, 159 loads, 139 definition/load pairs
(all stores). 20 loads in recover blocks remain UNKNOWN_NON_NORMAL_ENTRY.
Five new cross-block flows, all in app.LoadImage. This function correctly
checks the 20 MiB read cap, unlike the already reported response caps.

Source review of LoadImage revealed a separate blocking input bug:
os.Open before f.Stat means a FIFO without writer blocks before the
regular-file check. Actual Linux CLI ask --dry-run, regular PNG exit0,
 /dev/zero exit1, two FIFO trials each blocked over two seconds and then
immediately rejected after a nonblocking writer opened without data.
No API calls. The subprocess fixture has bounded waits and cleans up.
The experiment establishes a blocking window and its release mechanism,
not a measured infinite duration. See fixtures/image_fifo.py.

## Unit-step loop invariants (#35)

A separate inductive layer identifies signed SSA phi recurrences with
constant entries and direct +1 updates on all natural backedges. It uses
entry dominators, then edge-split dominators in a single iteration (latch
edges terminate rather than reenter the header). Mandatory pre/post
numeric guards bound each returning update; the maximum entry/latch cap
and minimum entry define the header invariant. The increment itself must
be representable before any post-guard can justify a next header value.
Other direct +1 uses can use the same invariant only within the dominated
iteration and with their own exact pre-guards. No iteration limit is used.
The independent checker reconstructs graph membership and mandatory guard
edges using reachability cuts rather than the generator's dominator sets.
Generic arithmetic and finite induction lemmas are checked in LoopBounds.lean;
this is not a formal proof of the exporter/checker or complete Go semantics.
Prior abstract witnesses are retained; no new application defect is claimed.
