# Gobra verification of loop obligations (#38, P2 of #36)

Input: 92 certificates from #35, archived at b85fe286c45c80f15224178b8b527ecda4336bcf.
Brain CLI source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Gobra v26.09, source d2c5af5450540c502855e53f4a5af1ba7630c41f,
OCI digest sha256:5e96431b06c2e6209aa767df9153bb4cf8b2620598598f1d7d3f3a74c09c14f9.
Official image inspected and labels/digest verified. Hosted Linux Docker,
network disabled for verification, overflow checking explicitly enabled.

Automatically generated 326 annotated functions: 92 base states, 142
latch steps, 92 target increments. No trusted declarations or assumed
function bodies. Arithmetic obligations are modular and conditional on
the invariant and guard facts extracted by our #35 graph checker.
For a post-increment guard, the increment must be safe even when the
guard rejects a returning latch. Each generated function verifies this
before returning a permitted successor. These are not verified whole-Go
translations, nor evidence that all actual program paths are feasible.
No general termination proof: Gobra verifies partial correctness here.

First run 46711009404 at 21d0821604ad7bac3916b3f78992173ace843deb:
326 obligations passed, all three invalid controls correctly rejected,
but hand-written loop examples reported three verification errors.
Our original receipt parser did not recognize the actual negative
diagnostic format. Both issues preserved in first/ evidence.

Second run 46711354435 at 9e3f71e933a59fcfa9cf31634f84f445fae1a37f:
explicit int64 upper bounds, explicit addition/subtraction rather
than ++/-- in the loop fixtures, and exact semantic rejection checks.
These changes jointly resolved the loop errors; their individual
causal contributions were not isolated. Three loops (pre-test,
post-increment, complementary relational invariant x+y=n) pass.
All 326 generated obligations pass again, byte-identical across both
runs and independent local generation. Invalid invariant, overflow,
invalid postcondition each rejected with exactly one expected
semantic diagnostic, not merely a nonzero process exit. Six generator
and receipt-parser tests pass. Both input and image identities verified.

Reproduce: .github/workflows/gobra-obligations.yml or
RUNNER_TEMP=/new/disposable/path qa/gobra/run.sh on a Docker host.
No production edits, paid inference, permanent services or upstream
mutation. Results do not extend the 91/41/25 disposition census by
themselves: they provide independent arithmetic verification.
Next research: extract relational loop invariants from SSA rather than
handwriting them; use the remaining 25 unknown operations as targets.
