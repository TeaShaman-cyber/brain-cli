"""Verify every expected row in baseline and prototype test receipts."""
import pathlib
import re
import sys
import json

pattern = re.compile(r"ROW mode=(\S+) arm=(\S+) exit=(\d+) bytes=(\d+) failures=(\d+)")
expected = {
    "ask-text","ask-json","ask-stream","ask-dry",
    "compare-text","compare-json","compare-dry",
    "council-text","council-json","council-dry",
    "decide-text","decide-json","decide-dry",
    "draw-path","draw-json","draw-dry","models-text","models-json",
    "ping-text","ping-json","config-path","config-get","config-list","update-check",
}
def read(path, fixed):
    text = path.read_text()
    rows = pattern.findall(text)
    assert len(rows) == 72
    assert {(mode,arm) for mode,arm,*_ in rows} == {(mode,arm) for mode in expected for arm in ("normal","zero","partial")}
    assert "STDERR_CONTROL PASS" in text and "ERROR_PRECEDENCE PASS" in text
    assert "WARNING: DATA RACE" not in text
    for mode,arm,code,n,failed in rows:
        code,n,failed=map(int,(code,n,failed))
        if arm=="normal":
            assert code==0 and n>3 and failed==0
        else:
            assert n==(0 if arm=="zero" else 3) and failed>0
            assert (code!=0)==fixed
    return {"modes":len(expected),"normal_pass":24,"fault_trials":48,"false_success":0 if fixed else 48}

if __name__=="__main__":
    d=pathlib.Path(sys.argv[1])
    print(json.dumps({"baseline":read(d/"baseline.txt",False),"prototype":read(d/"prototype.txt",True)},indent=2))
