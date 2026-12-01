# Required stdout delivery: cross-command failure matrix (#23)

Exact upstream source e92b230059a62aaba5b2e549f13bf2eaafe543ad.
24 modes across nine commands. Each mode has a normal sink, zero-byte
ENOSPC sink, and three-byte prefix followed by ENOSPC. The actual
runContext command execution boundary and upstream's local fake gateways
are used. No paid inference or external network requests. Draw output
files are independently checked for correct bytes in isolated directories.
Update --check uses the existing local fixture, not an installer.
Two separate controls distinguish best-effort stderr and preservation
of existing auth exit code.

Baseline 24/24 normal, 48/48 fault arms incorrectly return 0.
Prototype observes write failures at the single runContext boundary,
preserving existing error codes; only an otherwise successful command
becomes nonzero. 24/24 normal, 48/48 fault arms nonzero, both controls
pass. Full go test -race ./... and go vet ./... pass with prototype.
The choice of exitcode.Usage is provisional, not proposed as final
contract. The observer changes the writer interface identity and serializes
writes; optional interfaces and other platforms have not been exhaustively
tested. It detects write failures, not downstream acceptance or persistence.
It does not abort inference early, repair incomplete JSON, or retry requests.
The ENOSPC sink is injected io.Writer, unlike the actual OS /dev/full
subprocess tests from #21. No production changes or upstream mutation.

Reproduce in a disposable checkout of source.txt:
copy fixtures/output_matrix_test.go.txt to cmd/research_output_matrix_test.go,
then go test -race ./cmd -run '^TestResearchOutputMatrix$' -count=1 -v
(expect FAIL with 48 false successes).
Apply fixtures/output_observer.patch with git apply, repeat (expect PASS).
Run go test -race ./... and go vet ./....
Verify saved receipts using fixtures/verify_output_matrix.py <evidence-directory>.
