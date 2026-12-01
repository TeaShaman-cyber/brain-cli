# Bounded symbolic path refinement (#34)
Source upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Extractor 820d61804f6685bf7b8ac7dae09f072b7e38af5b.
Run qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.
Prior 171 arithmetic rows and 496 arithmetic replay cases byte-identical.
Investigate all 157 flagged sites using the new typed signed projection:
target-relevant reverse CFG reachability, path-specific simultaneous phi,
single-root affine expressions, same-root quadratic extrema, fixed-divisor
signed division, direct numeric guards and relations. Wrapping/nonaffine
results lose correlations conservatively. Opaque values, memory, calls
and unmodeled boolean conditions are nondeterministic; field summaries
are not assumed in this path exploration. Each operation is studied
from normal function entry. No exceptional-path or full Go soundness proof.
First pass 8 visits/block, 1200 states/site. Unknown sites retried once
with distance-to-target ordering, 24 visits/block and 2000 states/site.
Total 287883 processed states. Three safe-in-complete-model sites, 41
abstract witnesses and 113 unresolved budget-limited sites. The latter
are NOT safe or infeasible. A concrete operand assignment within the
abstract path domains does not guarantee simultaneous satisfaction of
all earlier branch conditions, opaque values or actual program inputs.
41 operand certificates and 1836 CFG edges independently validated;
the verifier checks arithmetic/identity, not concrete path feasibility
or completeness of exploration. No new SMT dependency.
Three discharged warnings in the bounded abstraction:
AskEngine.backoff doubling 2..8 seconds, humanBytes scaling
1024^2..1024^6, humanBytes exponent increment 1..5.
Native Go controls: 8 attempts including machine extremes, 10 byte
sizes including both int64 extremes, all pass with race detector.
The independent tests corroborate the model, not exhaustive Go proof.
Known ask timeout, Retry-After seconds, cache TTL, backoff margin and
decimal version operations retain abstract witnesses; no new
application defect established. Version digit loop reached on retry.
42 Python tests, Go test/vet, full existing pipeline including race,
Wolfram and Lean passed. Previous Lean theorems do not verify this
symbolic interpreter. Projection and three result artifacts exact replay;
the independent verifier and SQL validate recorded witnesses.
Control tests caught a block-index variable shadowing bug in the new
division transfer; repaired before acceptance. No production changes,
paid inference or upstream report. PR #6 held from previous regression.
