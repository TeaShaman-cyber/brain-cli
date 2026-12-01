# Upstream revision watch (#49)

A thin default-branch workflow independent of source-sync PR #6. It
runs daily at 04:23 UTC and on manual dispatch; the research branch
qa/upstream-watch also triggers it on push for validation. Scheduled
execution requires the workflow to be enabled on the default branch.

The research harness is pinned to 49cf944a0575db4071742ac9bb894198c3030dba
(#48, 325 named classifications). Each invocation resolves upstream main
to one exact commit, then checks the most recent available successful
receipt for the same branch and watcher/harness identity. The receipt
must have exact source provenance, all expected case IDs, permitted
statuses, consistent counts and exit zero. An identical source is skipped.
If no matching receipt is available (including expiry or lookup window
exhaustion), replay is required. API/read errors fail closed.

A changed revision is fetched by SHA and run on an ephemeral Linux runner,
using its declared Go toolchain. The existing matrix is never rebased
automatically. The run summary reports fixes, new regressions and known
failures that reappeared after a previous successful observed fix.
Regression/error runs remain red and are never reused to skip. Artifacts
retain raw results for 90 days (subject to repository policy); expired
observations are not durable historical authority. No upstream issue,
release, code sync, credentials for model services, or paid inference.
GitHub Actions read-only token is passed only to receipt discovery; no
privileged/self-hosted runner or secrets are required. This is a functional
QA check of upstream, not an adversarial-code attestation.

The schedule samples latest main, not every intermediate commit.
Receipt lookup is bounded to the latest 100 successful repo runs; a
busy repo may require replay even when unchanged. Watcher fingerprint
includes script and workflow bytes. Updating the pinned QA revision or
watcher intentionally invalidates old reuse. No default-branch gate is
claimed before merge and live verification.

Self-test: (cd qa/upstream-watch && python3 -B -m unittest -v)
