# Research map — read the relevant row, not the whole history

Baseline production source: icheer/brain-cli 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3 (Linux amd64, Go 1.27.3). Historical receipts are immutable, not proof of a later revision. Entry point: codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram. Exact tool versions and inputs in evidence directories. No persistent services required.

| Layer | Implementation (relative to qa/) | Invariant / boundary | Receipt |
|---|---|---|---|
| SSA + graph | codegraph/main.go, whole.sql | Build-selected source functions; static calls distinct from CHA/VTA possibilities; no dependency-body coverage claim | codegraph/evidence/whole-13, interval-30 |
| Reachability / SCC / shortest paths | codegraph/algorithms.py, algorithms.sql, GraphCertificate.lean | BFS/Floyd/Kosaraju/Kahn; Wolfram parity; Lean generic reachability checker, not full Go semantics | codegraph/evidence/algorithms-14 |
| Effects | codegraph/effects.py, effects.sql, EffectFixpoint.lean | Finite union least fixpoint; opaque effects remain unknown; not purity proof | codegraph/evidence/effects-15 |
| Error/resource protocols | codegraph/obligations.sql, error_slots.go, error_flow.sql, sonar_rules.sql | Normal CFG, typed slots; UNUSED not necessarily bug; Sonar adaptations only selected rules | codegraph/evidence/obligations-20, error-flow-21, sonar-19 |
| Dispatch | codegraph/value_flow.sql, value_verify.py | Dependency-aware VTA is possible calls, not observed paths | codegraph/evidence/value-24 |
| Provenance / matched calls | codegraph/provenance.go, matched.py | Tuple slot identity; callsite-matched return summaries; no general heap/capture/dynamic semantics | codegraph/evidence/provenance-25, matched-26 |
| Reaching definitions | codegraph/reaching.py, reaching.sql | Strong updates for direct nonescaping cells; allocation resets; exceptional entries unknown | codegraph/evidence/reaching-27 |
| Signed intervals | codegraph/numeric_projection.go, intervals.py, interval_flow.py | Machine wrap; CFG joins/widening; opaque ranges conservative; matched static numeric calls | codegraph/evidence/interval-30, interval-flow-31 |
| Fields | codegraph/field_projection.go, field_contracts.py | Normal nil-error return contracts and bounded field identity; unknown alias/escape remains top | codegraph/evidence/fields-32 |
| Arithmetic witnesses | codegraph/arithmetic_witnesses.py, generate_boundary_tests.py | Operand rectangles are not feasible paths; executable Go replay; reviewed adapters bind application inputs | codegraph/evidence/witnesses-33 |
| Symbolic paths | codegraph/symbolic_paths.py, verify_symbolic_paths.py | Affine values, bounded search, opaque nondeterminism; cutoff means UNKNOWN, not safety | codegraph/evidence/symbolic-34 |
| Unit-step induction | codegraph/loop_invariants.py, verify_loop_invariants.py, LoopBounds.lean | Constant bases, all latch inputs, mandatory edge guards; cut re-entry at header; prove increment before post-guard | codegraph/evidence/loop-35 |
| Independent queries | external-engines/queries/, compare.py | CodeQL source coordinates vs SSA; 147 calls / 116 discards / 3 read flows exact; default suite silence not proof | external-engines/evidence/37 |
| GoProve | external-engines/run.sh | Original SSA panic, x/tools compatibility arm; int64 overflow unsupported; warnings not confirmed bugs | external-engines/evidence/37 |
| Gobra | gobra/generate.py, run.sh, verify.py | 326 conditional arithmetic obligations from 92 certificates; pinned OCI, overflow enabled, negative controls; not whole-program proof | gobra/evidence/38 |

| Relational induction | codegraph/relational_invariants.py, gobra/generate_relational.py | Stuttering counter bounded by certified anchor; all latch values, mandatory guard before target; conditional Gobra proof | codegraph/evidence/relational-39 |

## Working checkpoint

#35: 157 previously flagged arithmetic sites = 91 safe within supported models, 41 abstract witnesses, 25 unknown. #38 verifies the arithmetic obligations independently, does not alter counts. #39 discharges 3 further sites: 94 safe, 41 abstract witnesses, 22 unknown; 13 generated relational obligations verified with Gobra. Keep previous witnesses, do not erase unknowns merely because a different analyzer is silent. Actual defects require runtime evidence. External-tool backlog #36 remains open. PR #6 synchronization separate from research; do not infer acceptance from green research runs.

For a new experiment: read only the matching implementation + receipt, confirm exact graph provenance, use existing fixtures and deterministic QA, persist new source/receipt. A generated certificate is an explicit contract between layers; a proof of arithmetic does not establish that its preconditions hold in the original program.

## Practical validation continuation (2026-12-01)

After #39, prioritize application-level counterexamples over enlarging
the analyzer without a concrete need. #40 edit-distance oracle and ranking
defect (upstream #12); #41 council permutation census and blind diagnostics
(upstream #13/#14); #42 state census and early JSON envelope (upstream #15);
#43 multi-model failure matrix and blind aggregate metadata (local only);
#44 process interruption and response custody (local only).
Receipts under codegraph/evidence/{suggest-40,council-41,state-42,failures-43,interrupt-44}.
Next: compare mixed-success cancellation, then response parsing/metadata
contracts. Keep upstream reports consolidated and distinguish verified
defects from documentation/diagnostic candidates. PR6 sync remains separate.
Full analyzer graphs are reproducible from whole_run.sh and archived hashes;
seven rebuilt directories retired during Cloud Shell #14 cleanup.

#45 mixed-success compare cancellation (four heartbeat-synchronized
native signal arms, exit0 as documented); terminal SSE metadata controls;
blind permissive incomplete-stream warning suppression reproduced in
compare/council, local only. Malformed middle-event tolerance boundary
recorded separately. Evidence codegraph/evidence/mixed-45.
Next: evaluate retry/failover custody with thinking-only and text deltas,
then prioritize outstanding practical defects and regression tests.

#46 retry/failover custody: 120 native CLI cases plus six quiet warning
controls (126 cases/210 requests). No stdout/JSON cross-attempt mixing;
stream-thinking stderr can contain failed and successful attempts, as
stdout-only commitment policy allows. Quiet drops permissive incomplete
warning in ask/compare/council: same root as #45 blind suppression.
Evidence codegraph/evidence/retry-46. Next: consolidate practical findings
and assess reproducible regression coverage before further analyzer work.

#47 practical regression matrix: qa/regression/matrix.py, usage in
qa/regression/README.md. Exact source baseline 195 named rows
(174 PASS, 21 KNOWN_FAIL), 14 classifier tests, full native Go suite/vet.
Known failures require exact markers; new fix and regression classified
separately, incomplete runs fail closed. Evidence codegraph/evidence/regression-47.
Next: integrate older practical arithmetic and resource counterexamples
without duplicating existing fixtures; then consider hosted CI trigger.

#48 boundary regression extension: 325 rows, 294 PASS/31 KNOWN_FAIL;
all 195 #47 statuses match. Earlier arithmetic/resource checks integrated;
74 stdout rows, 18 input arms and native resource checks pass. Timing-
dependent stress fixtures remain separate. Evidence codegraph/evidence/boundary-48.
Hosted validation on qa/boundary-regression uses pinned upstream source;
see qa/regression/README.md.

## Deterministic filesystem schedules

Existing #18: qa/concurrency/model.py and replay_draw.py, 20 legal
two-actor first-call schedules; 12 content violations, six also duplicate
paths; exact model/native instrumented parity. Evidence
codegraph/evidence/draw-deterministic-18. Fixed clock and gated OS-call
boundaries, not arbitrary syscall scheduling. Separate from 325-row
matrix. Upstream watch is manual-only per user clarification (#51,
PR52 merged); do not introduce new recurring runs. Next: investigate
exclusive allocation/unique temp ownership as a counterfactual, or
apply deterministic schedule controls to other resource operations.

#18 allocation counterfactual: qa/concurrency/replay_allocation.py,
four variants x 20 schedules (80/80 model/native parity). Violation
counts shared/replacing 12, shared/non-replacing 6, unique/replacing 18,
unique/non-replacing 0. Existing file and exhaustion controls pass.
Evidence codegraph/evidence/draw-allocation-18. No production patch;
hard-link portability and cleanup-failure semantics remain unverified.
Next: evaluate the same ownership/atomic-commit invariants for the
models cache, keeping maintainer's earlier decision in view.

#9 cache counterfactual: qa/concurrency/replay_cache_commit.py, 3 x 70
schedules with real readCache/writeCache, 210/210 exact model parity.
Lost-update counts stale68/reread40/serialized0; two actual process
flock controls pass, unrelated seed preserved. Evidence
codegraph/evidence/cache-commit-9. Upstream #2 declined, do not reopen
without real workload evidence. Linux research-only, lock failure,
deadlines, same-key freshness and portability remain open.

#9 cache failure custody: qa/concurrency/replay_cache_failure.py.
Five real SIGKILL boundaries, three injected I/O errors, one normal
control. Seven old / two new valid states, three orphan staging cases,
nine successful lock-release and recovery controls. Evidence
codegraph/evidence/cache-failure-9. Process death != power-loss durability.
No production patch or new upstream report; manual replay only.

#9 ambiguous completion: qa/concurrency/replay_cache_idempotence.py,
12 SIGKILL/replay scenarios, four unconditional overwrites versus zero
guarded; 12 stable repeated guards; four indistinguishable historical
pairs after intervening writes. Evidence codegraph/evidence/cache-idempotence-9.
Synthetic logical versions only; state convergence != historical receipt.
Next: evaluate atomic operation-ID receipt with effect, including
duplicate ID/different payload and crash-before/after transaction commit,
using an isolated test store if useful to Theseus projects.

#53 atomic operation receipts: standalone SQLite research, not Brain CLI
implementation. qa/concurrency/replay_operation_receipt.py: 36 process
death/retry arms, split effect-first8/12 and receipt-first8/12 inconsistent,
atomic0/12; eight actual duplicate-admission contention controls and four
SQL rollback controls pass. Evidence codegraph/evidence/operation-receipt-53.
Historical result distinct from current state; absent receipt does not bind
aborted request identity. Local transactional effects only; no external
exactly-once or PostgreSQL guarantee. Manual replay. Next: examine the
external-call boundary (durable admission vs uncertain remote completion)
as a separate protocol, without changing live agent journals.

#54 upstream v0.13.8 revalidation: evidence codegraph/evidence/revalidate-54.
Release 2b39edbc and main e3c61969, identical 325-row original classifications
(281 PASS/15 FIXED/16 KNOWN_FAIL/13 old-contract failures). Independent
review: 13 intentional range changes, one documented explicit rotate
policy, 15 remaining known failures. New focused fixture
regression/fixtures/release_0138_test.go.txt: 62 pass, two missing-order
JSON doc mismatches, actual schedules correct. Full upstream race tests
and vet pass both. Historical baseline untouched; no upstream writes.

#55 Council order confirmation: upstream d49fa550 including 2517f29;
unchanged #54 focused fixture 64/64 PASS (previous missing-order 2/2 fixed).
Full upstream race tests and vet pass. Evidence codegraph/evidence/council-order-55.
No unrelated baseline changes.
