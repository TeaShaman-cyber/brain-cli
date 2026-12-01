"""Offline cross-check of the saved CPU-run results and exact SSE payloads."""
import hashlib
import json
import pathlib
import subprocess
import sys

for path in map(pathlib.Path, sys.argv[1:]):
    subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=path, check=True,
                   stdout=subprocess.DEVNULL)
    summary = json.loads((path / "summary.json").read_text())
    rows = {r["case"]: r for r in summary["results"]}
    native = (path / "native.sse").read_bytes()
    assert hashlib.sha256(native).hexdigest() == summary["native_sha256"]
    assert native == (path / "exact_replay.sse").read_bytes()
    for name in ("exact_replay", "synthetic_nested_single", "synthetic_nested_multi", "synthetic_cut"):
        payload = (path / (name + ".sse")).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == rows[name]["sha256"]
        assert rows[name]["requests"] == 1

    def events(data):
        result = []
        parts = []
        for line in data.splitlines():
            if not line and parts:
                payload = b"\n".join(parts)
                result.append(payload if payload == b"[DONE]" else json.loads(payload))
                parts = []
            elif line.startswith(b"data:"):
                parts.append(line[5:].removeprefix(b" "))
        if parts:
            payload = b"\n".join(parts)
            result.append(payload if payload == b"[DONE]" else json.loads(payload))
        return result

    base = events(native)
    single = events((path / "synthetic_nested_single.sse").read_bytes())
    multi = events((path / "synthetic_nested_multi.sse").read_bytes())
    cut = events((path / "synthetic_cut.sse").read_bytes())
    assert single == multi
    assert len(base) == len(single) == len(cut)
    diffs = [i for i,(a,b) in enumerate(zip(base,single)) if a != b]
    assert len(diffs) == 1
    i = diffs[0]
    assert single[i]["metadata"] == {"usage": {"total_tokens":99}}
    assert {k:v for k,v in single[i].items() if k != "metadata"} == base[i]
    assert base[i]["choices"][0]["finish_reason"] == summary["native_finish_reason"]
    expected_cut = json.loads(json.dumps(base[i]))
    expected_cut["choices"][0]["finish_reason"] = None
    assert cut == base[:i] + [expected_cut] + base[i+1:]
    for name in ("direct_native","captured_native","exact_replay","synthetic_nested_single"):
        assert rows[name]["exit"] == 0
    assert rows["captured_native"]["json"]["content"] == rows["exact_replay"]["json"]["content"]
    assert rows["synthetic_nested_multi"]["exit"] == 5
    assert rows["synthetic_nested_multi"]["json"]["error"]["type"] == "incomplete"
    assert rows["synthetic_cut"]["exit"] == 5
    assert rows["synthetic_cut"]["json"]["error"]["type"] == "incomplete"
    for name,count in (("cache_sequential",2),("cache_parallel",1)):
        row = rows[name]
        assert row["entries"] == count and row["expected_entries"] == 2
        assert len(row["actual_gateway_responses"]) == 2
        assert len(row["commands"]) == 2
        assert all(x["exit"] == 0 and summary["model"] in x["json"]["models"] for x in row["commands"])
        assert all(summary["model"] in [x["id"] for x in r["data"]] for r in row["actual_gateway_responses"])
    print(f'{summary["model"]}: manifest, byte replay, semantic JSON equivalence, cut and cache receipts PASS')
