import json
from pathlib import Path

import pytest

from scripts.workcell_probe_retime import PARENT, ramps, metrics, SEPTIC, stretch


def test_retimed_profiles_and_shorter_counterexample():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-retime.json").read_text())
    assert data["parent_sha256"] == PARENT
    prior = ramps.archive("workcell-web-400-probe-septic.json",PARENT)
    refs = {(r["ramp_mm"],r["axial_mm_s"]):r for r in prior["cases"]}
    for row in data["cases"]:
        length = row["extended_mm"]
        assert length == row["original_mm"]*7/6
        assert row["breakpoints_mm"]==[25,540-length,540,610,610+length,1125]
        assert row["integrated_lift_mm2"]==.25*(70+length)
        assert row["added_area_mm2"]==.25*(length-row["original_mm"])
        for result in row["checks"]:
            speed = result["speed_mm_s"]
            ref = refs.pop((row["original_mm"],speed))
            assert result["required_ratios"]==pytest.approx(stretch(ref))
            q,s = ref["quintic"],result["retimed"]
            assert s==pytest.approx(metrics(SEPTIC,.25,length/speed))
            assert s["velocity_mm_s"]==pytest.approx(q["velocity_mm_s"])
            assert metrics(SEPTIC,.25,(length-.001)/speed)["velocity_mm_s"]>q["velocity_mm_s"]
            for k in ("acceleration_mm_s2","jerk_mm_s3","join_jerk_mm_s3","rms_jerk_mm_s3"):
                assert s[k]<q[k]
            for key,bounds in row["bounds_mm"].items():
                assert len(bounds)==5 and min(bounds)==ref["lower_mm"][key]>0
    assert not refs
