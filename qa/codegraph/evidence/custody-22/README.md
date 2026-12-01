# Cross-harness custody replay (#22)

Pinned reviewer source: TeaShaman-cyber/theseus-model-usage-lab
ef07ad606261a745b2669c2992793ae4bc87a183, issue #30. Reuse its
research/deepseek-harness/{response_journal,stream_evidence}.py and the public
research/runs/20261201-reviewer-cpu-replay/{first,second}/fixture.sse.
Fetch exact files at that revision into a temporary directory, naming
fixtures first-fixture.sse and second-fixture.sse. Verify inputs.sha256
from that directory; both fixture hashes also match the source archive.
Build Brain CLI from exact upstream e92b230059a62aaba5b2e549f13bf2eaafe543ad.
Run (no provider credentials):
    PYTHONPATH=/path/to/temp python3 -B qa/codegraph/fixtures/custody_replay.py /path/to/brain /path/to/temp/first-fixture.sse /path/to/temp/second-fixture.sse
All 8 loopback replay requests completed with expected dispositions.
Two real historical public CPU outputs (Phi-4-mini Q4, llama.cpp), no new
generation. Exact normal and ENOSPC payloads, synthetic missing-DONE and
missing-finish variants. Test-only HTTP proxy reuses the actual reviewer
journal and evidence decoder, not its entire production relay. Prompt hash
identifies the synthetic user text; wire hash identifies actual request
bytes, response hash recorded separately. Buffered capture with local
exclusive 0600 fsync/link publication before writing downstream.
2/2 normal outputs match journal final hash. 2/2 ENOSPC returns exit0 with
zero delivered stdout bytes, final recoverable before temporary cleanup.
2/2 missing DONE but stop present returns exit0 and same content; reviewer
custody deliberately rejects as not eligible. Distinct protocol policies,
not a new defect. 2/2 missing finish returns exit5/incomplete, no final
journal. WRITTEN is proxy write completion, not acknowledgement by client.
No private DeepSeek logs read or exported; no paid inference, production
changes, new proxy service or telemetry, no new upstream report. Journal
is opt-in test custody, not a proposed mandatory content retention policy.
