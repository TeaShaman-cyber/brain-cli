# Signed interval flow (#31)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Extractor 2c52a52568bbf4d9d6e108038cbb6bdb64fd1631.
Run qa/codegraph/whole_run.sh CLEAN_SOURCE NEW_OUTPUT --wolfram.
Baseline and refined interval rows refer to identical 171 arithmetic sites
and 34 selected sinks; all five refined artifacts reproduced byte-for-byte.
Normal CFG edge states use monotone union hulls and widening after eight
edge updates. A re-evaluation checks the final abstract states are closed
under transfer. SQL separately verifies arithmetic endpoints and flags,
site identities, direct cell RD counts and static callsites.
Only signed SSA values and supported operations are tracked; no full
alias, exception/recovery, reflection, heap, relational or dynamic-call
range model. All functions are separately analyzed at full parameter
ranges; matched static numeric calls additionally evaluate their actual
argument intervals and exact result slots. Recursive/depth/context limit
fallback returns full type range. No feasibility or whole-program proof.
Four signed nonescaping local-cell loads: two normal RD-linked (still
full range), two unvisited unknown. Synthetic Go fixture verifies
branch merge, strong overwrite, loop bound, distinct callsites and
tuple result slots, recursion fallback, and missing RD facts.
48 cached call contexts; 40 normal numeric result rows, 28 narrower
than machine type. 15,072 worklist block steps, 498 widening events.
Ten old may-wrap flags cleared within this model, none added or missing;
157 remain review candidates, not bug counts. Two sink bounds improved:
update retry sleep 1–2s; ping probe timeout at least 5s. ReadAllLimited
positive bound remains. Duration boundary witnesses for upstream #10
reproduced again (expected failing test), and corresponding two
arithmetic flags remain. 29 Python tests and extractor Go tests/vet
passed; whole pipeline race/coverage and earlier graph verification
including Wolfram and Lean passed. The previous Lean arithmetic model
is not a proof of this new worklist implementation.
No production changes, paid inference, or new upstream report.
PR #6 held pending HTTP status regression disposition.
