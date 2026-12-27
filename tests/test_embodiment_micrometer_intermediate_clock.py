import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_micrometer_intermediate_clock as study


def test_no_additional_clock_search():
    with pytest.raises(ValueError,match="Unregistered"):
        study.forecast(None,None,None,None,None,71)


def test_continuation_and_controls():
    path=os.environ.get("MICROMETER_INTERMEDIATE_REPORT")
    report=json.loads(Path(path).read_text()) if path else study.audit()
    base=study.prior.strip.io.pinned(study.SOURCE)
    assert report["start"]==base["start"] and report["action"]==base["action"]
    assert [r["trace_sha256"] for r in report["controls"]]==[base["old"]["trace"],base["run"]["trace_sha256"]]
    if report["forecast"]["allow"]:
        r=report["run"]
        assert study.prior.strip.io.digest(r["trace"])==r["trace_sha256"]
        assert r["trace"][0]==base["run"]["trace"][0]
        if r["checks"]["completed"]:
            assert r["trace"][-1]["time_s"]==2.25
            assert r["trace"][-1]["reference_q_rad"]==base["run"]["trace"][-1]["reference_q_rad"]
            assert r["trace"][64]["error_m"]==report["error_at_6s_m"]
        assert report["reserve_pass"]==(report["assessment"]["passed"] and all(r["checks"].values()) and
               r["peak_requested_nm"]<=3.58 and r["stress_pa"]<=91500)
    else:
        assert report["run"] is None and report["reserve_pass"] is None
    assert report["earliest_observed_passing_ticks"]==(72 if report["reserve_pass"] else 80)
