import json
import math
import pytest
from projects.manipulator import embodiment_demo_ik_schedule as screen


def test_archive_reproduces_with_aligned_sources_and_modes():
    data = screen.study()
    archived = screen.DATA / "embodiment-demo-ik-schedule-v1.json"
    assert archived.read_bytes() == (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert data["cases_sha256"] == screen.demo._digest(data["cases"])
    assert [c["change_m"] for c in data["cases"]] == [-.02,-.02,0.,0.,.02,.02]
    for independent,carried in zip(data["cases"][::2],data["cases"][1::2],strict=True):
        assert independent["design_sha256"] == carried["design_sha256"]
        assert independent["rows"][0] == carried["rows"][0]
        for i,(a,b) in enumerate(zip(independent["rows"],carried["rows"],strict=True)):
            assert a["source_row_id"] == b["source_row_id"]
            assert b["time_s"] == [0.,.35,.8,1.35][i]
            assert a["seed_rad"] == screen.demo.SEED
            assert b["seed_rad"] == (carried["rows"][i-1]["q_rad"] if i else screen.demo.SEED)
            for row in (a,b):
                assert row["within_limits"] and row["status"] == "reached" and row["residual_m"] <= .005
                assert row["interval"]["passes"] if i else row["interval"] is None


def test_observed_negative_speed_control_and_boundary():
    report = screen.study()
    neg = report["limit_negative_control"]
    assert neg["passes"] is False
    assert neg["peak_rad_s"] == pytest.approx(.186202,abs=1e-6)
    assert neg["rate_rad_s"] == report["cases"][1]["rows"][1]["interval"]["rate_rad_s"]
    assert screen.interval([1.],[0.],2.,.5)["passes"]
    for invalid in (0., math.nan):
        with pytest.raises(ValueError):
            screen.interval([0.],[1.],invalid,1.)
