# Allocation counterfactuals (existing #18)

No production change. Four experimental algorithms on a local Linux
filesystem, 20 legal two-actor schedules each. Three complete-operation
boundaries: name selection, staging write, publication including retry
or fallback. Independent Python model and real Go file operations match
all 80 rows; baseline rows exactly equal archived instrumented-source
observations in draw-deterministic-18. Two runs, both Go race-enabled.
11 Python tests pass (including census/tamper rejection); RED receipts
retained. The Go test intentionally records the deficient variants
as observations, not as passing custody assertions.

Shared staging + replacing publication: 12 mismatches, 6 duplicate paths.
Shared staging + non-replacing publication: 6 mismatches, 0 duplicates.
Unique staging + replacing publication: 18 mismatches, 18 duplicates.
Unique staging + non-replacing publication: 0 mismatches, 0 duplicates.
All counts are numbers of finite schedules, not incident probabilities.
The unique-only variant removes the shared-temp consumption failure that
sometimes forced a safe fallback, leaving stale name selection exposed.

Candidate: CreateTemp in destination directory, complete write and close,
then os.Link to a free final name; if it exists, try next name without
overwriting, then remove staging name. In the abstract model, private
staging preserves actor content until publication, and non-replacing
publication adds a fresh mapping; later publications cannot overwrite
previous results. This is a local invariant argument, not a machine
checked universal theorem. Control verifies existing file remains intact,
no final name before publication, successful content and staging removal,
explicit failure on bounded exhaustion and caller-owned cleanup.
The candidate deliberately uses 0600 test files; production permission
policy is not decided. Hard-link support, non-Linux behavior, power-loss
durability, unlink/write/close failures and full syscall interleavings
not established. In particular, link success followed by unlink failure
can leave a published result alongside an error: production semantics
must be decided before adopting. No guarantee against unrelated external
file edits or deletion. No lock service, new automation or upstream
notification. This is a counterfactual harness, not a tested production
patch. The 325-row matrix is unchanged.

Manual replay:
python3 -B qa/concurrency/replay_allocation.py /tmp/new-allocation-report
Output path must not exist; disposable Go source automatically removed.
