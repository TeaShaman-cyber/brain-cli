# Corpus lookup, 2026-12-01

Native repo-search query startup: 42 accepted split corpora, validated
catalog 46520e15ed5e97636f3730c2ac2e95402b100676b6a026dfba4452bf4e29ff9d.
Read-only evidence queries:
- Levenshtein: UNKNOWN, 42 searched, 0 unavailable, no hits.
- editDistance: UNKNOWN, 42 searched, 0 unavailable, no hits.
- reverse in clrs-lean: FOUND lexical hits on Turing/circuit encodings,
  not applicable to seat-order correctness.
- longest common subsequence in clrs-lean: FOUND lexical hits at
  source pin 9352a92ba9b1d44ad1349f9e57ac31c858ec81b8,
  src/CLRSLean/Chapter_15/Section_15_4_Longest_Common_Subsequence.lean
  lines 41-50, 432-451, 508-527 (certificate/reconstruction/correctness).
  LCS is not Levenshtein with substitution cost one.
- shortest path in clrs-lean: FOUND lexical hits at the same pin,
  src/CLRSLean/FourthEdition/Chapter_24/Section_24_2_Edmonds_Karp/S4_ExecutableBFS.lean
  lines 861-876 (BFS shortest augmenting path). Not a proof of 0-1 BFS
  for edit distance.

No theorem imported or copied, no claim of corpus proof. The independent
0-1 BFS oracle was written for this test using the mathematical edit graph,
not retrieved from the corpus. Direct edit-distance search was insufficient;
use the known graph technique and runtime differential validation instead.
