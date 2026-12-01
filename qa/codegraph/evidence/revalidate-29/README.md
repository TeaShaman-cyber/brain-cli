# Upstream v0.13.7 revalidation (#29)
Release source 037be999707453cf9f7ecfa747c9d0eefecf43b1.
Current main 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Sync PR #6 head 3119591d800a77f293a16b2bb96402a6062e283e.
Source diff after release: draw name cap 100->1000 and documentation/images.
Existing regression fixtures copied into disposable exact checkouts, run with
go test -race ./cmd -run '^TestResearch(UpdateReadError|BoundedDecideUpdate|InputLimitBoundary|OutputMatrix)' -count=1 -v.
Both revisions pass. CPU SSE replay: two historical actual model captures and
their controlled variants, no new inference. Script replay_cpu.py takes CLI binary
and qa/cpu/evidence/46570644484. Input manifests verified before replay.
8/8 outcomes per revision; exact rows match. Nested multi-line accepted, cleared
finish remains incomplete. Source current main also passes original stdout_failure.py
(real /dev/full) and bounded_response.py. 128MiB image fault rejected.
Known deferred: parallel image saves still fail 2/3 trial batches (one clean);
exhaustion persists at 1000 slots (fixture's n<100 changed to n<1000);
FIFO blocks twice without writer, controls pass. Cache lost-update accepted
by maintainer as a low-priority best-effort limitation, not re-tested in this arm.
CR-only SSE and missing DONE with stop are explicit intended dialect policies.
No production behavior changes in sync beyond upstream: only two README fence
deletions and existing QA. No paid inference or claim of live gateway coverage.
Mutation pilot 8/8, Go race suite and vet, Lean Completion passed on sync head.
Historical graph results remain pinned to their original source, not current main.
