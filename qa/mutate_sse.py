"""Curated single-site mutation pilot, isolated from working tree."""
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGET = pathlib.Path("internal/gateway/sse.go")
MUTANTS = {
    "done_is_completion": ('if res.FinishReason == "" {', 'if res.FinishReason == "" && !sawDone {'),
    "usage_is_completion": ('if res.FinishReason == "" {', 'if res.FinishReason == "" && res.Usage == nil {'),
    "invert_opt_out": ('if !c.AllowIncomplete {', 'if c.AllowIncomplete {'),
    "erase_incomplete_marker": ('res.Incomplete = true', 'res.Incomplete = false'),
    "lose_reasoning_alias": ('reasoning = d.Reasoning', 'reasoning = ""'),
    "ignore_finish": ('res.FinishReason = ch.Choices[0].FinishReason', 'res.FinishReason = ""'),
    "mislabel_done": ('end = "done"', 'end = "eof"'),
    "ignore_thinking_in_empty_check": ('res.Content == "" && res.Thinking == "" && res.FinishReason == ""', 'res.Content == "" && res.FinishReason == ""'),
}

def run(args, cwd):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, timeout=120)

def main():
    with tempfile.TemporaryDirectory(prefix="brain-mutation-") as temp:
        work = pathlib.Path(temp) / "repo"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "coverage.out", ".scannerwork"))
        target = work / TARGET
        original = target.read_text()
        baseline = run(["go", "test", "./internal/gateway", "-count=1"], work)
        if baseline.returncode:
            raise RuntimeError(baseline.stdout + baseline.stderr)
        results = {}
        for name, (old, new) in MUTANTS.items():
            if original.count(old) != 1:
                raise RuntimeError(f"{name}: source drift; expected exactly one site")
            target.write_text(original.replace(old, new))
            compile_result = run(["go", "test", "./internal/gateway", "-run", "^$"], work)
            if compile_result.returncode:
                raise RuntimeError(f"{name}: invalid mutation: {compile_result.stderr}")
            result = run(["go", "test", "./internal/gateway", "-count=1"], work)
            results[name] = "KILLED" if result.returncode and "--- FAIL:" in result.stdout else "SURVIVED" if not result.returncode else "UNKNOWN"
            print(name, results[name], flush=True)
            target.write_text(original)
        print(f"killed={list(results.values()).count('KILLED')}/{len(results)}")
        return int(any(v != "KILLED" for v in results.values()))

if __name__ == "__main__":
    raise SystemExit(main())
