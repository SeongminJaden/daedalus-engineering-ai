import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_grating_spring_motion as study


def test_signed_assist_only_at_shoulder():
    control = [1.,-2.,3.]
    assert study.assisted_torque(control,1,.5).tolist() == [1.,-2.5,3.]
    assert control == [1.,-2.,3.]
    assert study.assisted_torque(control,1,-.5).tolist() == [1.,-1.5,3.]


def test_reference_gates_and_endpoint():
    path = os.environ.get("GRATING_SPRING_MOTION_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    controls = study.io.pinned(study.SPRING)["holds"]
    for c in d["cases"]:
        reference = c["samples"]
        assert len(reference)==65 and reference[-1]["time_s"]==2.
        assert [r["tick"] for r in reference if r["stock_pairs"] is not None] == list(range(0,65,8))
        assert all(len(r["stock_pairs"])==10 for r in reference if r["stock_pairs"] is not None)
        for s in reference:
            assert s["assisted_nm"] == pytest.approx(study.assisted_torque(s["raw_nm"],1,s["spring"]["assist_nm"]).tolist())
        h, = (h for h in controls if h["donor"]==c["donor"] and h["stage"]=="end")
        assert reference[-1]["assisted_nm"][1] == pytest.approx(h["residual_shoulder_nm"])
        assert c["actual_tracking"] is None and c["modeled_pass"] == all(c["gates"].values())
