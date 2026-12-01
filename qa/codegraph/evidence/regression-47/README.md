# Practical matrix baseline (#47)

Source: 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Go 1.27.3 Linux amd64. Two runs, first then hardened runner, exact parity
of all 195 named classifications: 174 PASS, 21 KNOWN_FAIL, zero FIXED,
REGRESSION or ERROR. 21 means failing observations, not unique defects.
Existing upstream suite and go vet pass on a separate clean Git archive;
14 classifier unit tests pass. RED records show missing implementation
and subsequently missing pinned-baseline validation / unknown-status
fail-closed behavior before repair. Historical receipts #40–46 unchanged.
The replay logs include full Go JSON events, subprocess JSONL, stderr
and summary. No new upstream notification, paid calls or production edits.
No CI workflow added in this iteration. See qa/regression/README.md.
