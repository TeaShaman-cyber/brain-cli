# Interruption and response custody (#44)

Exact unchanged upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Build in clean checkout with go build -mod=readonly -o /tmp/brain-test .
Run python3 -B qa/codegraph/fixtures/interrupt_custody.py /tmp/brain-test
from research branch. Linux, local HTTP only, synthetic content.
Initial 12-case run retained; expanded 18-case run adds 429 Retry-After
10s backoff controls and fixes harmless fixture config mode 0644 to 0600.
Two actual signals SIGINT/SIGTERM, nine cases each. First-round request
barriers, observed stream stdout before signal, next serial round request
as causal proof of both completed initial speeches, and stderr retry
announcement as backoff barrier. All 18 exit130; 34 HTTP requests exactly
expected; no additional retry/fallback requests observed despite retry_max=2.
JSON parses and top-level error.code=130/type=interrupted. Council later
round JSON/text preserve both completed speeches; unfinished speech not
accepted as successful. Ask stream preserves already delivered prefix.
Max observed signal-to-exit 4.8ms, not a latency guarantee.
Compare mixed-success interruption is NOT covered; its documented
any-success exit0 policy differs from council. No assertion about SIGKILL,
startup/pre-request signals, server-side billing/cancellation completion,
Windows, or repeated signals.

Diagnostic observation: all ten canceled per-seat/leg streaming errors
across JSON cases map to code5/network/retryable=true; eight canceled
per-seat backoff errors map to code4/timeout/retryable=true. Aggregate
correctly reports intentional interruption. Source cmd/errors.go maps
unrecognized errors to network; engine.go wraps backoff context cancellation
as TimeoutError. Per-leg retryable is defined as possible success on future
resubmission, so true alone is not a proven contract violation. Classify
as diagnostic consistency candidate, not confirmed response loss or a
new upstream report. rounds_completed counts maximum recorded round
as previously observed #42; no new claim.

No production modifications, no paid requests, no additional upstream
publication. Existing native subprocess/loopback route sufficient; no
mathematical corpus lookup required for OS signal behavior.
