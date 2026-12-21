import itertools
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_payload_bounds as m


def test_archive_and_all_sensor_corners():
    data = m.study()
    archive = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-payload-bounds-v1.json").read_text())
    assert data == archive
    truth = data["synthetic_payload_kg"]
    noise = data["independent_per_reading_error_nm"]
    s = np.array([r["sensitivity_nm_per_kg"] for r in data["holds"]])
    y = np.array([np.subtract(r["sensor_nm"],r["zero_load_torque_nm"]) for r in data["holds"]])
    for signs in itertools.product([-1,1],repeat=4):
        fit = m.identify(s,y+noise*np.reshape(signs,(2,2))+[.5,-.23],noise)
        lo,hi=fit["feasible_mass_interval_kg"]
        assert lo <= truth <= hi
        assert abs(fit["strongest_channel_estimate_kg"]-truth) <= fit["maximum_estimate_error_kg"]+1e-14
    assert data["proposed_controller_masses_kg"] == pytest.approx(data["fit"]["feasible_mass_interval_kg"])
    assert data["fit"]["maximum_estimate_error_kg"] == pytest.approx(.000199140838)
    assert all(h["within_travel"] and h["min_static_joint_headroom_nm"]>0 for h in data["holds"])


def test_unobservable_and_inconsistent():
    s=np.ones((2,2))
    assert m.identify(s,s,.001)["status"]=="unobservable"
    assert m.identify(s,[[0,1],[1,1]],.001)["status"]=="inconsistent"
    with pytest.raises(ValueError):
        m.identify(s,s,-.001)
