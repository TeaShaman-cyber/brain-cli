# Upstream v0.13.8 revalidation (fork issue #54)

Pinned upstream release 2b39edbc3b04179c8bbf7c35510a442a9e7aa3ca and
main e3c61969fa50b2d3801b49e66636c3f00f225e6f, checked again with ls-remote.
Both use Go 1.27.3. Production code unchanged. The previously pinned 325-row
matrix and its historical baseline were not modified.

Both original runs: 281 PASS, 15 FIXED, 16 KNOWN_FAIL, 13 REGRESSION
under the *old* expectations, exit 1. The raw reports are retained.
All 325 classifications agree across release and main. The 13 failures
are deliberate range-contract changes: twelve old input-limit arms
and one old timeout arm. The new focused fixture independently verifies
explicit usage rejection, the reported accepted range, valid boundary
controls, and zero network requests on rejection. These are reviewed
as CONTRACT_CHANGED, not silently rebaselined.

Explicit two-seat rotate still repeats a speaker, as expected by the
new documented policy. It is reviewed as DOCUMENTED_EXPLICIT_POLICY.
The resulting reviewed census is 281 PASS, 15 FIXED, 15 KNOWN_FAIL,
13 CONTRACT_CHANGED, 1 DOCUMENTED_EXPLICIT_POLICY. These are test rows,
not distinct defects. No unexplained regressions in the old census.

New focused fixture: 64 leaf cases per revision, 62 pass and two
DOCUMENTED_ORDER_FIELD_MISSING failures. All sixteen dry-run schedules
match the independent oracle; real 2/3-seat transcripts match it too.
However, ordinary council --json omits the resolved order field that
DESIGN.md explicitly promises. Both actual successful response cases
reproduce the omission. The type councilJSON has no Order field;
councilDryRunOut does. This is a new documentation/API mismatch, not
a failure of the scheduling algorithm.

Focused verification uses the existing exact-census Go classifier,
with the two named diagnostics explicitly recognized, then labels them
NEW_DOC_MISMATCH in the separate reviewed report. The focused run was
repeated because the first invocation swallowed its exit code; the
verified runs capture exit 1, exact leaf census and markers. No other
focused failure or unexpected diagnostic. Each revision also passed
unmodified full go test -mod=readonly -race -count=1 ./... and go vet
-mod=readonly ./... (seven test packages; two packages have no tests).

Remaining known failures include explicitly declined scope and the
previous oversized-status classification problem. No claim that every
known failure is an accepted policy, or that all upstream issues are
resolved. No paid inference, real provider requests or external
comments/closures. No automatic watch changes.

Manual reproduction:
  python3 -B qa/regression/matrix.py . <exact revision> /tmp/new-report
For the focused fixture, extract the exact revision with git archive
into a new temporary directory; copy
qa/regression/fixtures/release_0138_test.go.txt to
cmd/research_release_0138_test.go in that copy, then run
  go test -mod=readonly -json -race -count=1 -run '^TestResearchRelease' ./cmd
Expect 62 passing leaves and the two named missing-order-field failures
on these revisions. Remove the injected test before full upstream QA.
