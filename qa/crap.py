"""Advisory CRAP using Go statement coverage and gocyclo v0.6.0."""
import csv
import pathlib
import subprocess
import sys

def report(profile, output):
    coverage = {}
    for line in subprocess.check_output(["go", "tool", "cover", "-func", profile], text=True).splitlines():
        location, _, percentage = line.split()
        if location == "total:":
            continue
        path, line_no, _ = location.rsplit(":", 2)
        path = path.removeprefix("github.com/icheer/brain-cli/")
        coverage[(path, int(line_no))] = float(percentage.rstrip("%")) / 100
    rows = []
    for line in subprocess.check_output(["go", "run", "github.com/fzipp/gocyclo/cmd/gocyclo@v0.6.0", "-ignore", r"_test\.go$", "cmd", "internal", "main.go"], text=True).splitlines():
        complexity, _, name, location = line.split()
        path, line_no, _ = location.rsplit(":", 2)
        cc = int(complexity)
        cov = coverage.get((path, int(line_no)))
        crap = None if cov is None else cc + cc**2 * (1-cov)**3
        rows.append((path, int(line_no), name, cc, cov, crap))
    rows.sort(key=lambda row: (row[-1] is not None, row[-1] or 0), reverse=True)
    with pathlib.Path(output).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["path", "line", "function", "complexity", "statement_coverage", "crap"])
        writer.writerows(rows)
    print(f"measured={sum(row[-1] is not None for row in rows)} unmeasured={sum(row[-1] is None for row in rows)}")
    for row in rows[:10]:
        print(row)

if __name__ == "__main__":
    report(*sys.argv[1:])
