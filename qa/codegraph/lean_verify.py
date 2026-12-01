"""Re-run Lean kernel checks and compare every result with the prior Wolfram/Python evidence."""
import json
import pathlib
import subprocess

qa = pathlib.Path(__file__).resolve().parents[1]
lean = pathlib.Path.home() / ".elan/bin/lean"
raw = subprocess.check_output([str(lean), "--run", "CacheState.lean"], cwd=qa, text=True)
rows = []
for line in raw.splitlines():
    if line.startswith("ROW "):
        _, schedule, stale, merged = line.split()
        rows.append([schedule, int(stale), int(merged)])
assert "sorryAx" not in raw, raw
base = qa / "codegraph/evidence/cache-interproc"
python_rows = json.loads((base / "slice.json").read_text())["rows"]
wolfram_rows = json.loads((base / "wolfram-result.json").read_text())["rows"]
assert len(rows) == 20 and len({r[0] for r in rows}) == 20
assert rows == python_rows == wolfram_rows
print(raw, end="")
print("Lean/Python/Wolfram: 20/20 exact row match")
