import json
import numpy as np
import pytest

from physics.dynamics.equations import mass_matrix
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_forward import ROOT,SEED,hold,study


def test_archived_frozen_equilibrium_and_saturated_control():
    result=study()
    archived=json.loads((ROOT/"embodiment-forward-v1.json").read_bytes())
    for row,old in zip(result["cases"],archived["cases"],strict=True):
        assert row["design_sha256"]==old["design_sha256"] and row["within_sampled_joint_limits"]
        assert row["final_tool_position_error_m"]==pytest.approx(old["final_tool_position_error_m"],abs=1e-10)
        if row["condition"]=="equilibrium":
            assert row["final_qd_rad_s"]==pytest.approx([0.]*6,abs=1e-12)
            assert row["final_q_rad"]==pytest.approx(SEED,abs=1e-12)
        else:
            assert row["saturated_steps_by_joint"]==[0,20,0,0,0,0]
            assert row["final_tool_position_error_m"]>.04


def test_first_acceleration_replays_saturation_imbalance():
    arm=build_arm()
    step=hold(arm,[10,2,10,10,10,10],steps=1)["first_step"]
    assert mass_matrix(arm,SEED,2700.) @ step["qdd_rad_s2"]==pytest.approx(
        np.array(step["applied_nm"])-step["requested_nm"],abs=1e-11)
    with pytest.raises(ValueError):
        hold(arm,[10.]*6,dt=.1)
