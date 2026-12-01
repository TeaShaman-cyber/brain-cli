# Typed limit arithmetic (#28)
The extractor classifies the exact SSA second argument of io.LimitReader:
integer constant, runtime int64 addition of one, or UNKNOWN. This does not
prove a reachable overflow or absence of bounds checks. Constant folding
also means a source-level constant +1 appears as CONSTANT.
The six dry-run tests use actual command handlers, isolated test config,
small synthetic input and no external network. At 4096 and MaxInt64-1,
all preserve input. At MaxInt64, six commands/modes return valid JSON and
exit zero while the supplied marker disappears. The underlying signed
addition wraps; the nonpositive LimitReader count yields EOF without bytes.
No claim of a frequent real-world trigger or security exploit.
Reproduce on exact upstream from upstream-source.txt by copying
qa/codegraph/fixtures/input_limit_boundary_test.go.txt into cmd/research_input_limit_boundary_test.go
and running go test -race ./cmd -run '^TestResearchInputLimitBoundary$' -count=1 -v.
Expect six failing boundary subtests and twelve passing controls.
No production change.
