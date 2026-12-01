# Model suggestion algorithm (#40)

Exact source 26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3.
Repo Search results are in repo-search.md; direct edit-distance lookup
UNKNOWN, related algorithm references only. Independent 0-1 BFS on the
edit graph (prefix-position vertices, equal-character edges cost zero,
insert/delete/substitute cost one) checks the real Levenshtein function
on every pair of 121 strings of length 0..4 over {a,b,茶}: 14641/14641
match. This is finite differential coverage, not a proof of all inputs.

The documented prefix-first policy in internal/app/resolve.go:68 and
existing TestSuggest are stronger than the implementation's traversal
order. It appends approximate matches and prefix matches in traversal
order, then truncates to five. Two direct function reproductions fail:
cache ordering and sorted aliases preceding cache. Prefix-first control
passes. Actual CLI: refresh models via localhost, then ask for gpt-4o
against a 404 response. Four preceding approximate matches: prefix
gpt-4o-mini included (in fifth position, not first). Five preceding
approximate matches: gpt-4o-mini omitted. Both return exit5 and valid
JSON; defect is in stderr recommendation ranking, not failure classification.
No actual model requests. No production edits or claim of security impact.

Reproduce on clean source: copy fixtures/suggest_oracle_test.go.txt to
internal/app/research_suggest_test.go and fixtures/suggest_cli_test.go.txt
to cmd/research_suggest_cli_test.go. Run:
go test -count=1 -v ./internal/app -run '^TestResearch(EditGraph|PrefixPriority)$'
go test -count=1 -v ./cmd -run '^TestResearchPrefixPriorityCLI$'
Expected nonzero due to the documented priority violation. Controls and
oracle test pass. Keep these tests outside upstream production tree.
