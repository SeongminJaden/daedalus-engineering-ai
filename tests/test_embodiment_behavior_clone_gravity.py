import json
import math

import pytest

from projects.manipulator import embodiment_behavior_clone_gravity as m


def test_replay_and_signed_distance():
    result=m.study()
    stored=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-gravity-v1.json").read_text())
    assert result==stored and len(result["comparisons"])==4
    for row in result["rows"]:
        assert row["gravity_shift_base_m"][1]<0
        shifted=[x+y for x,y in zip(row["rigid_residual_base_m"],row["gravity_shift_base_m"])]
        assert math.dist(shifted,row["corrected_residual_base_m"])<1e-14
        assert math.hypot(*shifted)==pytest.approx(row["corrected_error_m"],abs=1e-14)
        assert row["extreme_root_normal_stress_pa"]==max(abs(row[k]) for k in ("root_normal_min_pa","root_normal_max_pa"))
        assert row["wrench_check_error_nm"]<1e-10
        assert row["finite_vs_linear_tool_error_m"]<1e-10
    assert all(c["short_minus_reference_m"]["corrected_error_m"]<0 for c in result["comparisons"])


def test_failures_and_mismatched_endpoint():
    missing={"plant_dt_s":1/384,"final_q_rad":None,"passes":False}
    assert m.endpoint(None,missing,None)["status"]=="missing_final_state"
    arm=m.fb.bc.build_arm()
    with pytest.raises(ValueError,match="archived distance"):
        m.endpoint(arm,dict(missing,final_q_rad=[0.]*6,endpoint_goal_error_m=300.),[0.,0.,0.])
