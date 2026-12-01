# Cache failure custody (existing #9)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Research-only Linux test of the existing writeCache operation inside
the proposed stable-inode flock critical section. No production changes.
The generator extracts a test-only duplicate of writeCache, checks each
replacement is unique and verifies inverse substitution recovers the
original function. Checkpoints and three I/O wrappers are the only
behavioral interventions. Disposable Git archive, race-enabled native
Go test executable; no real providers or external network.

Five actual subprocess SIGKILL arms at explicit boundaries (locked,
created, written, closed, renamed); three injected failure arms (write,
close, rename) and one normal control. Write injection performs a real
partial staging write then returns EIO; close injection closes the real
file then reports EIO; rename injection returns EIO without publication.
These are simulated error returns, not evidence of physical disk failure.
Every arm independently verifies JSON and exact expected contents; seven
old-state arms preserve original bytes, two new-state arms preserve both
entries. Three prepublication kills leave exactly one temporary file.
Injected failures and normal completion leave no staging residue.
The original writeCache returns no status, so returning from an injected
failure is expected best-effort behavior; not a new unambiguous API defect.

Independent Python flock acquisition after process termination succeeds
in all nine arms. A new process then commits successfully, both entries
present, stable lock inode unchanged; existing orphan staging files
remain untouched. This verifies recovery, not an orphan reclamation
algorithm. All experiment directories retired by TemporaryDirectory.
20 concurrency unit tests pass; initial RED retained.
No observed race detector diagnostics in the primary runs.

Limitations: process death is not kernel crash or power loss; no fsync
durability guarantee, arbitrary syscall interruption, non-Linux behavior,
or remote filesystem semantics established. The injected close failure
models a return value, not every possible real close failure. Lock
acquisition deadlines and orphan cleanup policy remain open. No new
upstream report: maintainer declined original cache issue #2 pending
real workload evidence. No matrix rebaseline or automatic schedule.

Manual replay:
python3 -B qa/concurrency/replay_cache_failure.py /tmp/new-failure-report
