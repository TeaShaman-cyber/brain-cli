# Ambiguous completion and replay (existing #9)

Research-only Linux experiment against exact upstream source
26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3. Reuses the existing test-only
writeCache checkpoint generator and real readCache/writeCache functions.
The new conditional merge is a test harness counterfactual, not production
FetchModels behavior. The timestamps encode synthetic logical versions;
ordinary wall-clock time is not a validated freshness or operation-ID
contract. All state lives in disposable temporary directories.

Two actual SIGKILL checkpoints (closed before publication, renamed after
publication but before acknowledgement), three intervening histories
(none, newer version, conflicting equal version), two replay policies
(unconditional, version-guarded): 12 arms. Every arm verifies actual
JSON state, all values including an unrelated entry, exit status, and
the model's expected outcome. Unconditional replay overwrites intervening
data in four arms; guarded replay preserves it in all four. Guarded
outcomes: applied 1, already_current 1, superseded 2, conflict 2.
The first run and strengthened replay match all 12 original outcomes.
A further guarded replay in each arm leaves bytes and inode unchanged
(12/12). All child success paths require exact expected acknowledgement;
the applied path independently reads the target after writeCache returns.

Four pairs of distinct original crash histories produce identical
pre-replay SHA256 after an intervening update. Thus superseded or conflict
does not determine whether the original operation committed historically.
Safe state convergence is not a historical exactly-once receipt.
An application requiring historical completion must persist a stable
operation identity and outcome atomically with the effect (or use an
equivalent transaction protocol); this experiment does not implement that
protocol. No claim about arbitrary provider requests, real wall-clock
freshness, same-key business policy, power loss, or remote filesystems.
Race-enabled Go child binary; 24 Python concurrency tests pass; initial
RED retained. No production edits, paid calls, upstream publication or
new automatic triggers. Upstream #2 remains declined.

Manual replay:
python3 -B qa/concurrency/replay_cache_idempotence.py /tmp/new-replay-report
