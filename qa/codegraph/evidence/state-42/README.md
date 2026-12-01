# Council state census and JSON error contract (#42)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Copy ../../fixtures/council_state_test.go.txt into cmd/research_council_state_test.go
of clean source and run:
go test -count=1 -race -v ./cmd -run '^TestResearch(CouncilStateModel|JSONErrorEnvelope)$'

Independent finite model: three seats, three rounds; each seat either
never fails or fails in one of rounds 1/2/3 (HTTP 404). 4^3 histories
times three scheduling strategies = 192 cases. Independent active-set
and queue transitions, per-success usage (3,2,5). All 192 match exact
transcript entries/order/success flags, terminal status, exit code,
maximum recorded round, known usage totals and request counts.
1197 local HTTP requests; no races observed. No retries, interruption,
arbitrary provider usage or larger state space claimed. Completed status
with final-round failures follows existing implementation/test semantics;
not classified as defect. This is finite differential validation.

README.md:23 promises exactly one JSON object with --json, error.code
matching exit code. Eight syntactically valid invocations fail that
contract: ask/compare/council with negative max-output-tokens or malformed
extra-body; council with rounds=0 or invalid order. All exit1, stderr
diagnostic present, stdout empty, no HTTP requests. Shared root: semantic
option validation returns before deferred JSON writer registration.
Three missing-configuration controls return exit7 and matching JSON
error.code. Initial fixture wrongly expected exit6, corrected to actual
ConfigMissing=7 from internal/exitcode/exitcode.go. Initial log retained.
Council configuration-error status empty observed but no separate defect
claim pending schema clarification. Excluded mutually exclusive output
modes and parser-level unknown flags to avoid ambiguity.

Repo Search Turso+Kusto state transition query: 42 corpora, lexical FOUND,
graph DEGRADED (two lexical hits lacked declaration IDs); no directly
applicable formal state model retrieved. Reference model written locally.
No production edits, paid inference, or upstream publication. Candidate
for one consolidated report after maintainer has time to review earlier
issues. No claim maintainer objects to our reports.
