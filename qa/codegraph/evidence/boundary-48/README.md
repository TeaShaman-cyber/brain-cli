# Boundary matrix extension (#48)

Source: upstream main 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Go 1.27.3 Linux amd64. Extend #47 from 195 to 325 named rows.
All 195 older statuses match exactly. 130 additions: 120 PASS and 10
KNOWN_FAIL. Overall 294 PASS, 31 KNOWN_FAIL, zero FIXED, REGRESSION
or ERROR. The ten added known observations cover duration wrap,
Retry-After wrap, cache TTL, numeric version, backoff margin (two
observations), and four oversized HTTP-status classification cases.
They are not ten independent root causes.

Formerly repaired behavior: 74 stdout matrix rows (24 output modes x
three arms, plus stderr and error precedence controls), 18 input limit
arms, six decide/update size controls, two update read-error arms,
three native /dev/full cases, four native models/draw cap cases pass.
The native draw test uses a 128MiB+1 synthetic response on localhost.
Template boundaries from #33 are instantiated exactly. Seven adapted
fixtures strengthen historical assertions without changing archived
originals. The timeout fixture treats a usage rejection without an
HTTP call as a potential valid fix, not proof of correct diagnostic
wording. TTL and Retry-After predicates match specific observed failures.
No claim of all valid fixes being recognized by implementation-coupled tests.
The native resource parser checks row census and terminal exit; exceptions
and incomplete output fail closed. 17 classifier tests pass; initial
RED confirms missing additions. Production source not changed; existing
full suite independently passed at identical source in #47.

FIFO, parallel file/cache races and time-window filename exhaustion
remain separate research/stress fixtures; they are not represented as
deterministic regression rows here. No new upstream notification, no
paid calls. Branch-scoped hosted validation is configured separately;
it does not establish a scheduled/default-branch gate.

Hosted verification: GitHub Actions run 46736954675 SUCCESS, exact head
dd524c3f02d286197ce5a23a3ad3a6882fb0aca6. Downloaded named artifact
and independently compared complete source provenance and all 325
classifications to local receipt; identical. Raw hosted logs retained.
No schedule/default-branch promotion.
