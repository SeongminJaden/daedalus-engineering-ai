import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_behavior_clone_static_compensation as model


def test_archive_and_equilibrium():
    result=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-static-compensation-v1.json"
    assert result==json.loads(path.read_text())
    assert result["minimum_travel_margin_rad"]>1.48
    assert result["inertia_verification_error_kg_m2"]<1e-12
    for row in result["cases"].values():
        assert row["exceeding_joints"]==["j5_wrist_pitch"]
        assert row["inverse_torque_residual_nm"]<1e-12
        assert row["forward_equilibrium_residual_rad_s2"]<1e-10
        assert row["torque_headroom_nm"]>8
        assert max(abs(np.array(row["component_clipped_static_torque_error_nm"])))>1e-5


def test_recorded_vs_required_correction_sign_and_cap():
    cases=model.study()["cases"]
    for k,j5,hits in (("2mm",-4.4067105718,46),("3mm",4.3273103813,38)):
        row=cases[k]
        assert abs(row["required_rad_s2"][4]-j5)<1e-9
        assert row["recorded_last_rad_s2"][4]==np.sign(j5)*3
        assert row["recorded_capped_updates_by_joint"]==[0,0,0,0,hits,0]
        assert np.isclose(row["integral_cap_headroom_rad_s2"][4],3-abs(j5))
