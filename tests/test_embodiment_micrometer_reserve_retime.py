import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_micrometer_reserve_retime as study


def test_fixed_clock_registration():
    with pytest.raises(ValueError,match="clock"):
        study.forecast(None,None,None,None,None,79)


def test_retimed_evidence():
    path=os.environ.get("MICROMETER_RETIME_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    p=study.strip.io.pinned(study.selection.NEXT)
    row,=(r for r in p["rows"] if r["start"]==d["start"])
    old=row["executions"][row["methods"]["isotropic"]["execution"]]
    assert old["action"]==d["action"] and old["ik"]["retarget_q_rad"]==d["end_q_rad"]
    assert old["run"]["trace_sha256"]==d["old"]["trace"]
    if d["forecast"]["allow"]:
        r=d["run"]
        assert study.strip.io.digest(r["trace"])==r["trace_sha256"]
        assert r["trace"][0]==old["run"]["trace"][0]
        if r["checks"]["completed"]:
            assert r["trace"][-1]["time_s"]==2.5
            assert r["trace"][-1]["reference_q_rad"]==old["run"]["trace"][-1]["reference_q_rad"]
            assert d["old_deadline_error_m"]==r["trace"][64]["error_m"]
        assert d["reserve_pass"]==(d["assessment"]["passed"] and all(r["checks"].values()) and
            r["peak_requested_nm"]<=3.58 and r["stress_pa"]<=91500)
    else:
        assert d["run"] is None and d["reserve_pass"] is None
