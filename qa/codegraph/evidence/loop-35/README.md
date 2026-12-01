# Guarded unit-step induction (#35)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Extractor d3e78b9665243d5a704b66acdb0abc694f877d4b.
Reproduce: qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.

The prior 157 symbolic dispositions are unchanged as baseline. 92
certificates over direct +1 SSA updates/uses, 142 latch checks (with
repeated latches across target certificates), 88 prior budget-unknown
sites discharged in the inductive model; three previous complete-model
safe results retained; all 41 abstract witnesses retained, 25 unknown.
No additional path exploration budget required for induction.
Mandatory guards use edge-split dominance; independent checker uses
edge deletion and reachability, checks original CFG/SSA coordinates,
all header predecessor inputs and arithmetic certificate conditions.
A strict post-increment guard bounds the next header input, not the
current increment; the base and induction proof must establish that
the current increment itself cannot wrap. Pre-guards can bound the
increment on its own execution path. No assumption of exact iteration
count or concrete path feasibility. Exceptional control flow, arbitrary
recurrences, unsigned operations, heap and unmodeled dependencies are
outside this proof. Generic Lean lemmas verify arithmetic induction,
not the implementation of the graph extractor or all Go semantics.

Actual Go SSA fixtures and exhaustive 1024 small 4-bit combinations
(pre/post, strict/nonstrict, all base and limit values), bypass, tamper,
unsafe step and entry negative controls. Initial independent checker
incorrectly rejected header dominance when the post-guard was in a later
block; corrected start-vertex handling and added a regression fixture.
46 Python tests, Go test/vet, full clean replay including race, Wolfram
and Lean pass. Three new result artifacts exactly reproduced; previous
symbolic result CSV exactly unchanged. No new application bug confirmed,
no upstream mutation, no production changes and no paid inference.
