# Council schedule and blind diagnostics (#41)

Source: unchanged upstream 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Copy ../../fixtures/council_contracts_test.go.txt into cmd/research_council_contracts_test.go
of a clean upstream checkout and run:
go test -count=1 -v ./cmd -run '^TestResearchCouncil(Permutation|RotateBoundary|BlindError)$'

Finite permutation census: n=2..64, r=1..n, all three strategies:
6237 rows, all permutations; rotate gives each seat each position once over
n rounds. Actual CLI with four rounds and all successful loopback replies:
n=2 has two same-speaker boundaries between serial rounds 2/3 and 3/4;
n=3,4,5 have none. Round 1 is parallel and excluded from this assertion.
For start s, last seat is (s-1) mod n, next start (s+1) mod n;
these coincide iff n divides 2, i.e. n=2 in the supported n>=2 domain.
Thus rotate's one-position shift, full positional balance and unconditional
no-back-to-back guarantee cannot all hold for two seats. This is a
documented property mismatch (help, DESIGN.md, seatOrder comment), not a
permutation defect. No change in scheduling policy proposed as necessary.
Dropouts were not studied for the boundary property.

Blind JSON: neutral successful replies control passes, four speeches,
completed status. With one 404 from a gateway naming vendorB/fixture-beta,
both speaker labels remain anonymous, exit0/partial and two entries as
expected, but transcript[1].error.message contains the real model ID.
The caller did not inject real IDs into user content or successful replies.
stderr mapping is expected. Source cmd/council.go record closure constructs
Message from firstLine(sp.Err.Error()) without blind redaction. Scope:
host-facing blind adjudication JSON, not credential exposure or a security
claim; no claim to sanitize arbitrary self-identification by models.

Repo Search: catalog 46520e15ed5e97636f3730c2ac2e95402b100676b6a026fdba4452bf4e29ff9d.
Turso+Kusto graph-search permutation in clrs-lean FOUND, three seeds, but
matrix/priority permutation hits not directly applicable to seat rotation.
Modular arithmetic graph-search DEGRADED, three lexical source hits lacked
graph IDs. DuckDB deps permMatrix_inv FOUND with zero edges; no useful proof
transfer established. No need for helper ranking without applicable roots.
The modular argument and native test were derived locally, not imported
from the corpus. No production changes or paid inference.
