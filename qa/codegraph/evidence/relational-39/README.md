# Stuttering-counter relational induction (#39)

Exact source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3; implementation
97a765c982fd59084bfd98615e9722a0cda29af2. The compact working map is
qa/ALGORITHM_MAP.md. Reproduce via qa/codegraph/whole_run.sh CLEAN_SOURCE
NEW_OUTPUT --wolfram, and qa/gobra/run_relational.sh on a Docker host.

A certified unit-step counter y anchors a second counter x which either
stays unchanged or increments by one on every returning latch. Constant
entry values establish x >= lower and x <= y + offset. All returning
phi operands are matched, and a mandatory strict post-increment guard
of the anchor precedes each target increment. This proves x+1 fits its
signed width before it executes. Generation uses edge-split dominance;
checker uses independent reachability cuts and verifies the anchor
certificate. Existing prior certificates and their arithmetic models
remain prerequisites; exceptional control flow, arbitrary recurrences,
heap and unmodeled dependencies are outside scope.

Three real relations: runCompare:483, runCouncil:719 and :740. All have
x=0, y=-1 at entry and offset=1. Three of the previous 25 unknown sites
are discharged in the relational model. New census: 94 safe within
supported models, 41 abstract witnesses retained, 22 unknown. No
application-level defect is claimed.

Actual SSA fixtures: conditional increment passes; step of two and
unsafe initial offset remain unsupported; altered certificate rejected.
47 Python tests, Go test/vet, full clean replay with Wolfram and Lean
pass. New certificates/results/summary exactly reproduced; previous
loop result CSV unchanged.

Hosted run 46714130630, exact implementation head, succeeded. Gobra
v26.09 pinned OCI digest (same as #38), overflow enabled, independently
verified 13 generated arithmetic obligations (3 bases, 7 returning
steps, 3 targets). The deliberately false two-counter step postcondition
was rejected semantically. Seven Gobra generator/receipt tests pass.
Both generated inputs byte-identical with local generation. These are
conditional arithmetic proofs, not a verification of all Go paths.
No production edits, paid inference, permanent services or upstream writes.
