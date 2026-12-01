#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${RUNNER_TEMP:?}/relational-gobra"
mkdir -p "$out/generated" "$out/logs"
image=ghcr.io/viperproject/gobra@sha256:5e96431b06c2e6209aa767df9153bb4cf8b2620598598f1d7d3f3a74c09c14f9
git -C "$here" rev-parse HEAD > "$out/experiment.txt"
printf '%s\n' "$image" > "$out/image.txt"
(cd "$here" && python3 -B -m unittest discover -p 'test_*.py') 2>&1 | tee "$out/tests.txt"
python3 -B "$here/generate_relational.py" "$here/../codegraph/evidence/relational-39/certificates.jsonl" "$here/../codegraph/evidence/loop-35/certificates.jsonl" "$out/generated"
cp "$here/fixtures/invalid-relational.gobra" "$out/generated/"
docker pull "$image"
docker image inspect "$image" > "$out/image-inspect.json"
for arm in relations invalid-relational; do
 set +e
 timeout 90 docker run --rm --network none --memory 6g --cpus 2 -v "$out/generated:/input:ro" "$image" --overflow -i "/input/$arm.gobra" >"$out/logs/$arm.txt" 2>&1
 rc=$?
 set -e
 echo "$rc" >"$out/logs/$arm.exit"
 cat "$out/logs/$arm.txt"
done
python3 -B - "$out" <<'PY'
import re,sys,json
from pathlib import Path
p=Path(sys.argv[1]);a=(p/'logs/relations.txt').read_text();b=(p/'logs/invalid-relational.txt').read_text()
assert (p/'logs/relations.exit').read_text().strip()=='0' and re.findall(r'Gobra found (\d+) errors?\.',a)==['0']
assert (p/'logs/invalid-relational.exit').read_text().strip()=='1' and re.findall(r'Gobra found (\d+) errors?\.',b)==['1'] and 'Postcondition might not hold' in b
assert not any(x in (a+b).lower() for x in ('timed out','terminated abnormally','aborted by an exception','exception in thread'))
(p/'summary.json').write_text(json.dumps({'obligations':len(json.loads((p/'generated/relations.json').read_text())),'positive':'PASS','negative':'REJECT'},indent=2)+'\n')
PY
