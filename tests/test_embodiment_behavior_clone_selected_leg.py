import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_selected_leg as m


@pytest.mark.parametrize("wall",[2,3])
def test_selected_geometry_state_and_command_boundary(wall):
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-selected-leg-v1.json").read_text())
    m.fb.bc.verify(d)
    selection=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    release=m.fb.dynamics.load(m.previous.SOURCE,selection["source_sha256"])
    label=f"{wall}mm"
    case=d["cases"][label]
    assert case["selected_wall_mm"]==selection["cases"][label]["static_selection"]["selected_wall_mm"]==wall
    assert case["initial_state"]==release["cases"][label]["final"]
    assert case["discarded_integral_accel_rad_s2"]==release["cases"][label]["final_integral_accel_rad_s2"]
    assert any(case["initial_state"]["v_rad_s"]) and any(case["discarded_integral_accel_rad_s2"])
    assert case["second_leg"]["trace"][0]["speed_m_s"]==pytest.approx(case["initial_state"]["tcp_speed_m_s"])
    assert np.array_equal(case["applied_jump_nm"],np.subtract(case["first_leg_applied_nm"],case["last_hold_applied_nm"]))
    assert case["max_abs_jump_nm"]==max(abs(np.array(case["applied_jump_nm"])))
    assert len(case["second_leg"]["trace"])==52 and case["final_verification"]["eligible"]
    for phase in ("second_leg","final_hold"):
        assert case[phase]["clipped_updates"]==0 and case[phase]["clearance"]["observed_sampled_pass"]
