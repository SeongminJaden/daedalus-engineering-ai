import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_base_retarget as m


def test_archive_and_frame_with_fixed_stand():
    archived = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-base-retarget-v1.json").read_text())
    m.fb.bc.verify(archived)
    assert archived == m.study()
    assert archived["passes"] and archived["retarget_path"]["sample_count"] == 145
    for row in archived["rows"]:
        np.testing.assert_allclose(np.array(row["world_command_m"])-row["raised_base_command_m"],m.SHIFT,atol=1e-15)
        assert np.linalg.norm(row["retarget_world_command_residual_m"]) == pytest.approx(row["ik"]["retarget_error_m"])
        assert row["original_world_command_error_m"] > .049
        assert row["retarget_world_goal_error_m"] < .0001
    assert archived["retarget_path"]["worst"]["ground"]["margin_m"] < archived["original_path"]["worst"]["ground"]["margin_m"]


def test_unreachable_command_preserved_then_continues():
    _,_,pair,_,_,arm,_ = m.replay.source.matched.inputs()
    q = np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    xyz = m.forward_kinematics(arm,q).tool_position()+m.SHIFT
    targets = np.array([[5.,0.,0.],xyz])
    failure, good = m.solve_knots(arm,[q,q],targets,targets)
    assert failure["ik"]["position_status"]=="outside_reach_bound"
    assert not failure["ik"]["success"]
    assert good["ik"]["success"] and good["ik"]["retarget_error_m"]<1e-12
