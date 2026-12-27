import json
import math
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_grating_gravity_attribution as study


def test_cap_equality_and_nonfinite_input():
    assert study.verdict({"torque_nm":3.7},{"torque_nm":3.7})["passed"]
    with pytest.raises(ValueError,match="Nonfinite"):
        study.verdict({"torque_nm":float("nan")},{"torque_nm":3.7})


def test_static_endpoint_parity_and_payload_control():
    path = os.environ.get("GRATING_GRAVITY_REPORT")
    doc = json.loads(Path(path).read_text()) if path else study.audit()
    src = study.io.pinned(study.ARCHIVE)["target"]
    for r,old in zip(doc["rows"],src["rows"],strict=True):
        w, = old["executions"].values()
        assert r["motion_forecast_sha256"] == study.io.digest(w["forecast"])
        assert r["start"] == old["start"] and r["physical_motion_passed"] is None
        load,empty = (r["controls"][key]["stationary_knots"] for key in ("loaded","empty"))
        assert [s["q_rad"] for s in load] == [s["q_rad"] for s in empty]
        assert len(load) == 65 and r["stationary_endpoint_eligible"] == load[-1]["passed"]
        for tick in (0,64):
            for k in doc["limits"]:
                assert math.isclose(load[tick][k],w["forecast"]["samples"][tick][k],rel_tol=1e-10,abs_tol=1e-12)
        assert load[-1]["stress_pa"] > doc["limits"]["stress_pa"] > empty[-1]["stress_pa"]
        assert load[-1]["torque_nm"] < doc["limits"]["torque_nm"]
