# Deterministic two-call saveImage schedules (existing #18)

Source exact 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3. No production
edits. qa/concurrency/replay_draw.py extracts saveImage into a test-only
duplicate in a disposable Git archive, adds an explicit per-actor gate
argument, replaces time.Now with a fixed test clock and wraps the three
filesystem calls Stat, WriteFile, Rename. All substitutions occur exactly
once and inverse substitution reconstructs the original source slice.
The wrappers execute the actual OS calls; the first invocation of each
call type per actor is gated, later invocations including fallback execute
normally. Two disjoint real temporary directories, distinct one-byte
synthetic inputs with forced PNG mime, no model calls. The generated
instrumented function is included for review. The original source stays
unmodified.

The independent Python model enumerates all C(6,3)=20 linear extensions
of the two three-operation chains. It assumes whole-call atomicity and
models the second name when the first is already allocated, shared temp
overwrite and removal on rename, and fallback after a missing temporary
file. This is a finite abstraction, not the complete set of syscall
interleavings or a proof of all real execution paths. Every row matched
the actual gated Go execution in both observation and strict safety runs.
20 schedules, 40 successful returns per run, 12 schedules have content
mismatch, six of those also duplicate successful paths. Eight preserve
both data and unique paths, including both serial controls. Strict
safety run exits nonzero with exactly 12 expected violation markers;
no race detector warnings. No claim that 12/20 is real-world frequency.
This establishes deterministic witnesses for existing issue #18 rather
than a new bug or a security vulnerability. Native uninstrumented
concurrent reproduction remains available in the prior #18 evidence.
The model's 5 unit tests pass; initial missing-module RED retained.

Repo Search: catalog 46520e15ed5e97636f3730c2ac2e95402b100676b6a026dfba4452bf4e29ff9d,
42 corpora. linearizability UNKNOWN, no graph seeds. interleaving lexical
FOUND with three seeds, graph DEGRADED (one missing declaration ID).
Hits on unrelated unary frame and fermion constructions; no proof
transfer established. DuckDB/symbolic branch ranking not used because
no applicable seed. Reuse earlier #10 finite schedule technique.

Run from research checkout:
python3 -B qa/concurrency/replay_draw.py /tmp/new-draw-report
Output path must not exist; checkout and injected test files automatically
retired. The replay is intentionally pinned to source, not a general
regression fixture for arbitrary refactored versions. The current 325-row
matrix remains unchanged. No new automatic trigger or upstream publication.
