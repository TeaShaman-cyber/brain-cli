# Practical regression matrix

From the research checkout, with a locally fetched exact upstream commit:
```sh
python3 -B qa/regression/matrix.py . 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3 /tmp/brain-report-new
```
The report path must not exist. Source is extracted from Git in a disposable
temporary directory, fixtures injected only there, Go tests run with race
detector, native subprocess fixtures run against a freshly built binary.
Linux/Go toolchain required; use the upstream go.mod toolchain.
No model requests except localhost fixtures; Go dependency downloads may
use network. Logs and summary.json remain in the requested report directory.
No push, fetch, scheduled job, upstream mutation or service is performed.

PASS: expected control passes. KNOWN_FAIL: exact named failure with
the expected marker, or a pinned missing-warning observation persists.
FIXED: that named failure now passes or warning returns. REGRESSION:
unexpected Go leaf failure or previously present warning disappears.
ERROR: runner/fixture failure, missing/duplicate/skipped terminal, unexpected
parent/package failure, race/panic/build failure, invalid census or baseline
hash. Python fixture assertion failures are conservatively ERROR, requiring
inspection before attributing to source versus harness. Setup failures may
terminate before summary generation and must be treated as execution errors.
Exit 0 permits known failures; exit 1 indicates regression; exit 2 indicates
classified execution error. Do not equate exit 0 with all contracts passing.
The two-seat rotate exception is documentation-related; FIXED there only
means the observed scheduling property changed, not that every possible
documentation-only resolution was detected.

Scope: #40–46, 34 Go leaf cases (including large finite internal censuses),
161 native subprocess rows, 195 result rows. Not a count of individual
mathematical comparisons or unique bugs. Older #29 and arithmetic
counterexamples remain separate. Historical evidence is pinned by SHA256;
do not rebaseline from a newer run automatically. The mixed-custody fixture
no longer asserts that the old warning defect must persist; classify it here
instead. Other explicit fixture assumptions may need review when upstream
intentionally changes policy. No automated hosted CI/schedule installed yet;
this is the executable local regression entrypoint.

Self-test:
```sh
(cd qa/regression && python3 -B -m unittest -v test_matrix)
```

## Boundary extension (#48)

The current matrix includes 325 named rows (baseline 294 PASS, 31
KNOWN_FAIL). The original 195 rows remain unchanged; 130 additions reuse
earlier arithmetic and resource counterexamples, including generated
integer boundaries, 74 output-matrix rows, 18 input-limit arms and native
/dev/full and oversized HTTP/PNG controls. Adapted fixtures are in
qa/regression/fixtures; original research files and receipts are unchanged.
Some earlier tests express implementation-specific assumptions: a different
valid fix may require review. The matrix treats a different failure as
a regression/error, not an expected failure. Timing-dependent stress
fixtures (FIFO, concurrent image/cache writes, filename exhaustion)
remain separate. A branch-scoped GitHub Actions workflow verifies the
exact pinned baseline, not a recurring schedule or default-branch gate.
