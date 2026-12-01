# Atomic operation receipts (#53)

Standalone synthetic SQLite experiment, motivated by cache replay #9.
This is not Brain CLI production behavior or a migration proposal.
SQLite 3.45.1, Python 3.12.3, isolated temporary databases, DELETE and
WAL journal modes, synchronous FULL, explicit BEGIN IMMEDIATE. No live
database, external service, inference call or installed dependency.

State is a singleton integer counter. Effect increments it; receipt
binds a stable operation ID to its exact integer request and historical
result. A writes +3; process death occurs at after_first, before_commit,
or after_commit (before acknowledgement). Independent operation B then
writes +10; A retries with +3 or conflicting +4. Compare effect-first
split commit, receipt-first split commit and one atomic transaction.
All 36 observed state/receipt/outcome triples agree with independent
finite oracle. Inconsistent final state vs recorded effects: 8/12 for
each split strategy, 0/12 atomic. Both split strategies are intentionally
negative controls. A second same-request retry verifies unchanged state.
All final snapshots include integrity_check and B's historical receipt.
Counts are finite cases, not failure probabilities.

Eight actual concurrent child-process controls across both journal
modes and both payload orders. First process holds its transaction
before commit; second observes SQLITE_BUSY at BEGIN IMMEDIATE with
zero timeout, then waits. First commits; second returns historical result
for identical payload or conflict for different payload. One committed
effect and one receipt in every case. Four SQL constraint-error controls
(duplicate receipt ID after effect, CHECK failure after receipt; both
journal modes) verify exact rollback and successful recovery. The
strengthened replay matches all original crash and contention rows.
30 concurrency Python unit tests pass; initial missing-module RED retained.

Important scope: an uncommitted operation leaves no receipt, so its ID
may subsequently be bound to a different payload. If the original
admission must bind the ID even before effect commit, that requires a
separate durable admission contract. Historical result is not current
state: after B commits, replay of A returns A's original result.
Guarantee is at-most-one committed local database effect per retained ID
under cooperative transaction protocol, not exactly-once remote API
execution. Receipt retention/expiry, ambiguous external billing, network
partition, failover, power loss, arbitrary interruption during COMMIT,
and PostgreSQL behavior are not tested. No adoption into Dreaming Worker
or Session Search assumed. No production edits or upstream publication.

Repo Search: catalog 46520e15ed5e97636f3730c2ac2e95402b100676b6a026dfba4452bf4e29ff9d,
42 corpora. linearizability UNKNOWN, no graph seeds. idempotent lexical
FOUND, graph DEGRADED (one missing declaration ID). Hits concern metric
codes, formal O_D modules and algebraic complexity, not transaction
protocols. No applicable proof transfer; no DuckDB or helper branch
ranking without relevant seed. Finite oracle derived locally.

Manual replay:
python3 -B qa/concurrency/replay_operation_receipt.py /tmp/new-receipt-report
No automatic trigger. Temporary databases automatically removed.
