# Retry/failover custody and quiet diagnostics (#46)

Exact unchanged upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Build in clean checkout: go build -mod=readonly -o /tmp/brain-test .
From research checkout: python3 -B qa/codegraph/fixtures/retry_custody.py /tmp/brain-test
Linux native subprocesses, loopback only, synthetic content.
120 retry/failover cases: 4 output modes x 3 delta prefixes x 4 failure
types (401/404/500 in-stream errors, missing finish_reason) x 2 retry
limits =96; 24 additional same-model recovery cases with retry_max=1.
Six permissive warning cases across ask/compare/council with quiet on/off.
Total 126 cases, 210 requests. Reference outcomes derive from documented
policy; assert exact request sequence, exit code, stdout, successful
model/content/thinking/usage and no stale thinking in buffered text mode.
All reference custody assertions pass. Eight successful stream-thinking
arms contain both failed-attempt and successful-attempt reasoning in
stderr. Only emitted stdout content forbids retry/failover by design.
This is a provenance/usability observation, not an asserted bug.
No claims about arbitrary network timing, providers or billing.

Confirmed diagnostic contract violation: all three commands explicitly
promise that quiet mode retains warnings/errors (cmd/{ask,compare,council}.go
flag help). With require_finish_reason:false, exit0 and empty finish_reason
are expected, but the documented incomplete-stream warning is present in
all three normal controls and missing in all three quiet cases. This
extends #45 blind warning suppression: same engineStderr=io.Discard
mechanism; do not count as three unrelated defects. Strict default
remains unchanged. Fixture captures observed warning boolean for these
six cases; use receipt comparison to identify counterexamples.
No production edits, paid inference, new upstream notification or
mathematical corpus retrieval (native protocol test sufficient).
