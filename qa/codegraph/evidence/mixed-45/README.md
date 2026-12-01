# Mixed completion and SSE metadata (#45)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Build in clean checkout: go build -mod=readonly -o /tmp/brain-test .
From research checkout: python3 -B qa/codegraph/fixtures/mixed_custody.py /tmp/brain-test
Linux native subprocesses, loopback only, synthetic content.
Initial 16-case receipt retained; final 17-case/31-request run adds a
valid middle-event control and explicit strict/incomplete classification
and warning checks. Four isolated concurrent subprocesses use the
unmodified 15s heartbeat reporting 1/2 done as a causal completion
barrier, then send SIGINT/SIGTERM. Both JSON and text modes deliver
the completed answer, exit0, as documented any-success semantics.
JSON preserves content, thinking, usage, failure row; no extra requests.
Completed stream metadata controls for ask/compare/council accept usage
after finish_reason before DONE and retain reasoning.

Confirmed warning-policy mismatch: compare and council, strict vs
explicit require_finish_reason:false, blind vs normal (8 arms).
Strict all-failed returns exit5/incomplete in both modes. Permissive
normal returns exit0 and documented stderr warning; permissive blind
returns exit0 but loses that warning. All permitted incomplete rows
have empty/absent finish_reason and retain usage; callers can still
inspect that field. Root: cmd/compare.go and cmd/council.go use
io.Discard for engineStderr in blind mode; engine.go emits the warning
to this writer. No claim that strict default silently accepts missing
finish_reason. No claim of real provider loss or vulnerability.
Strict mode also accepts a malformed middle JSON event followed by a
valid finish_reason/usage/DONE, silently omitting that event; valid
middle-event control retains its text. This is a demonstrated tolerance
boundary, not a new unambiguous contract defect: upstream intentionally
tolerates unparseable fragments and defines nonempty finish_reason as
completion signal. No inference that corruption occurred in real traffic.

No paid inference, production edits, or upstream publication. Scope
excludes Windows, signal races before handler installation, arbitrary
provider dialects, and server-side billing/cancellation completion.
No new analyzer machinery needed. Repo Search not necessary for this
native process/protocol test.
