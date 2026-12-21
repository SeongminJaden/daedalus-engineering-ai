import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_fixed_replay as m


def test_translation_changes_position_but_not_orientation():
    _,_,pair,_,_,arm,_ = m.model.source.matched.inputs()
    q = np.asarray([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    goals = np.array([m.forward_kinematics(arm,k).tool_position() for k in q])
    states = [m.fb.reference(q,tick)[0] for tick in range(73)]
    row = m.score(arm,states,q,q,goals)
    assert row["original_world_reference_rms_m"] == pytest.approx(.05)
    assert row["max_angle_vs_original_reference_rad"] < 1e-12
    for knot in row["knot_errors"]:
        np.testing.assert_allclose(knot["task_residual_world_m"],[0.,.05,0.],atol=1e-14)
    assert m.score(arm,states[:24],q,q,goals)["final_angle_vs_original_reference_rad"] is None


def test_paired_archive_same_clock_and_fixed_scoring():
    doc = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-fixed-replay-v1.json").read_text())
    m.fb.bc.verify(doc)
    assert doc["original_replay_verified"] and doc["source_sha256"]==m.SOURCE_SHA
    prior = m.fb.dynamics.load(m.previous.SOURCE,m.previous.SOURCE_SHA)
    for i,hz in enumerate(("192","384")):
        old,new = (doc["rates_hz"][hz][n] for n in ("original","retargeted"))
        assert old["fixed_goal_error_m"] == pytest.approx(prior["cases"]["aligned_matched"][i]["world_endpoint"]["fixed_goal_error_m"])
        assert old["checks"]["tracking"] and not old["checks"]["endpoint"]
        assert new["passes"] and new["checks"]["endpoint"]
        assert new["final_angle_vs_original_reference_rad"] > .09
        assert new["fixed_goal_error_m"] == new["knot_errors"][-1]["task_error_m"]
        assert new["requested_headroom_nm"]>0 and not new["clipped_updates"]
    assert abs(doc["endpoint_refinement_change_um"]["retargeted"]) < 2
