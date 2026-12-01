"""Generate a test-only duplicate with four exact seams; run and compare."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from model import schedules,simulate

ROOT=Path(__file__).resolve().parents[2]
REV='26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3'

def generate(source):
    start=source.index('func saveImage(')
    end=source.index('\n// extFor',start)
    body=source[start:end]
    replacements=[
        ('func saveImage(data []byte, mime string, stderr io.Writer)', 'func researchSaveImage(data []byte, mime string, stderr io.Writer, g *researchDrawGate)'),
        ('time.Now()', 'g.now()'),('os.Stat(', 'g.stat('),
        ('os.WriteFile(', 'g.write('),('os.Rename(', 'g.rename(')]
    for old,new in replacements:
        if body.count(old)!=1:raise ValueError('unexpected source seam '+old)
        body=body.replace(old,new)
    # Check that reversing all replacements reconstructs the exact source slice.
    restored=body
    for old,new in reversed(replacements):restored=restored.replace(new,old)
    assert restored==source[start:end]
    return '''package cmd
import("io";"os";"fmt";"path/filepath";"github.com/icheer/brain-cli/internal/i18n")
'''+body

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir()
    with tempfile.TemporaryDirectory(prefix='brain-draw-schedule-') as td:
        src=Path(td)
        tar=subprocess.run(['git','-C',str(ROOT),'archive',REV],capture_output=True,check=True)
        subprocess.run(['tar','-xf','-','-C',str(src)],input=tar.stdout,check=True)
        original=(src/'cmd/draw.go').read_text()
        generated=generate(original)
        (out/'instrumented.go.txt').write_text(generated)
        (src/'cmd/research_draw_instrumented_test.go').write_text(generated)
        (src/'cmd/research_draw_schedule_test.go').write_bytes((ROOT/'qa/concurrency/draw_schedule_test.go.txt').read_bytes())
        import os
        for strict in (False,True):
            env=dict(os.environ,RESEARCH_REQUIRE_SAFE=str(int(strict)))
            p=subprocess.run(['go','test','-mod=readonly','-race','-count=1','-v','./cmd','-run','^TestResearchDeterministicDraw$'],cwd=src,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            (out/('strict.txt' if strict else 'observations.txt')).write_text(p.stdout)
            assert p.returncode==int(strict),p.stdout
            assert 'WARNING: DATA RACE' not in p.stdout
            rows=[json.loads(line.split('DRAW_ROW ',1)[1]) for line in p.stdout.splitlines() if line.startswith('DRAW_ROW ')]
            expected=list(schedules())
            assert len(rows)==len(expected) and {r['schedule'] for r in rows}==set(expected),p.stdout
            for r in rows:
                assert r==dict(schedule=r['schedule'],**simulate(r['schedule'])),r
            violations=sum(bool(r['duplicates']+r['mismatches']) for r in rows)
            assert p.stdout.count('SAVE_CUSTODY_VIOLATED')==(violations if strict else 0)
            if not strict:
                (out/'rows.json').write_text(json.dumps(sorted(rows,key=lambda r:r['schedule']),indent=2)+'\n')
        summary=dict(source=REV,source_sha256=hashlib.sha256(original.encode()).hexdigest(),schedules=len(rows),violations=violations,duplicates=sum(r['duplicates']>0 for r in rows),mismatches=sum(r['mismatches']>0 for r in rows),both_success=2*len(rows))
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(summary)
if __name__=='__main__':main()
