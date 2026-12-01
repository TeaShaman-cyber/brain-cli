# Multi-model failure matrix and blind metadata (#43)

Exact upstream source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Copy ../../fixtures/multimodel_failures_test.go.txt into cmd/research_multimodel_test.go
of clean source and run:
go test -count=1 -race -v ./cmd -run '^TestResearch(MultiModelFailureMatrix|BlindMetadata)$'

Six independent fixture outcomes: complete SSE, truncated SSE with DONE but
no finish_reason, HTTP 401, 429, 404, 500. Two seats, Cartesian product,
compare and single-round council, retry_max=0. All 72 cases / 144 requests
match the reference outcomes, per-seat errors, successful content,
aggregate exit and error.code, and exact request counts. Both runs passed
the matrix, no races reported. Expected nonzero overall test result is
caused by the blind metadata counterexamples. This does not cover timeout,
retry scheduling, cancellation, permissive incomplete mode or arbitrary
provider dialects. Prior multi-round dropout census is #42.

Blind controls: two commands x success / mixed named 404 / all generic
401 x blind on/off = 12 cases. Nine pass, three fail the identity contract.
Both success/blind controls and council/all-generic/blind pass.
Both commands expose provider-supplied real IDs in per-seat error.message
for mixed named failure (council already reported upstream #13, compare
is the analogous path). New distinct root: compare all-generic/blind
exposes both real model IDs in top-level error.attempted_models, even
though provider error body never names a model. cmd/compare.go deferred
writer assigns e.AttemptedModels = models rather than display names.
Normal-mode controls retain identities as expected. No real credentials
or provider calls. No claim of security vulnerability; functional blind
adjudication contract only. Do not treat arbitrary successful model
self-identification as this defect.

Initial narrower fixture verified the aggregate case; final fixture adds
cross-command controls and preserves the initial log for provenance.
No production edits or upstream publication. Candidate for consolidated
follow-up to existing #13 only after review/approval; avoid duplicate
issues and excess maintainer notifications. No new graph machinery needed.
