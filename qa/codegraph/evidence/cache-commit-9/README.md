# Cache commit counterfactuals (#9)

Pinned upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Earlier native CLI loopback reproduction (#9) and finite model (#10)
establish stale whole-cache replacement loses distinct gateway entries.
This extension uses actual unmodified readCache/writeCache in a disposable
source archive. Seed a third independent entry, then enumerate every
C(8,4)=70 ordering of two four-stage chains (initial read, abstract
successful fetch, optional reread, commit). Three variants: original
stale snapshot, reread before commit without serialization, serialized
reread+merge+commit as one abstract stage. Actual file IO is sequentially
driven at the chosen stage boundaries, not all syscall interleavings.
All 210 model/native rows agree, exact repeat parity; 68/70 stale and
40/70 reread schedules lose an actor entry, 0/70 serialized. All present
entries' values and timestamps checked, seed preserved. Counts are not
incident probabilities. No real network calls in this experiment.

Separate real Linux child-process controls for both acquisition orders:
both read before either lock, one acquires a stable separate lock inode,
the other nonblocking flock reports EWOULDBLOCK and then waits. First
commits/releases; second acquires, reads current cache, commits. Both
exit successfully; both updates and seed present. The lock is not held
during abstract fetch/preparation. These controls demonstrate the
candidate mechanism, not a production implementation or latency benchmark.
No race detector warnings; 17 concurrency Python tests pass. RED retained.
Manual replay: python3 -B qa/concurrency/replay_cache_commit.py /tmp/new-cache-report

Unverified: non-Linux and remote filesystem lock semantics, same-key
freshness policy, context-aware lock deadline, failed/partial writes
(writeCache silently discards errors), crash durability, non-cooperating
writers. A production design must not lock the replaced JSON inode or
remove the stable lock file while in use. No global proof, no production
patch, no changes to 325-row baseline or manual-only watch.

Upstream #2 declined this cache race for the expected usage pattern and
invited real workload evidence before reopening. This is a research
counterfactual, not new real-world usage evidence; do not reopen or notify
maintainer. No paid calls.
