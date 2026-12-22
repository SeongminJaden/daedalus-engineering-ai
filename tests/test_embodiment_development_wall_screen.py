import json
import numpy as np
import pytest
from projects.manipulator import embodiment_development_wall_screen as model


def test_baseline_reproduction_and_thin_section_loads():
    path=model.prior.model.DATA/"embodiment-development-wall-screen-v1.json"
    data=json.loads(path.read_text())
    assert data.pop("content_sha256")==model.prior.model._digest(data)==model.study()["content_sha256"]
    for case in data["cases"]:
        for w in case["walls"]:
            t=w["wall_mm"]/1000
            area=.05*.07-(.05-2*t)*(.07-2*t)
            assert w["mass_kg"]==pytest.approx(2700*case["length_m"]*area)
            assert np.all(np.linalg.eigvalsh(w["inertia_com_kg_m2"])>0)
            assert [r["step"] for r in w["rows"] if r["effective"] is None]==[0,27]
            assert all(r["gravity"]["torque_passes"] for r in w["rows"])
            assert all(r["effective"]["torque_passes"] for r in w["rows"][1:-1])
        peak=lambda w: max(r["effective"]["tip_displacement_m"] for r in w["rows"][1:-1])
        assert peak(case["walls"][0])<peak(case["walls"][1])<peak(case["walls"][2])
