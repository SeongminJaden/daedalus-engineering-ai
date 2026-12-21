import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_pose_support as m


def test_frame_change_preserves_translated_residual_and_fixed_goal_sign():
    goal = np.array([1., 2., 3.])
    score = m.target_scores(goal-np.array([0., .001, 0.]), goal)
    assert score["original_error_m"] == pytest.approx(.001)
    assert score["translated_goal_error_m"] == pytest.approx(.001)
    assert score["fixed_goal_error_m"] == pytest.approx(.049)


def test_regenerates_frame_comparison_and_preserves_failed_geometry():
    doc = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-pose-support-v1.json").read_text())
    m.fb.bc.verify(doc)
    pytest.importorskip("build123d", reason="Exact archive replay uses the original CAD kernel")
    assert m.study() == doc
    assert doc["geometry"]["cad_distal_face_center_m"] == pytest.approx([.15,0.,0.])
    assert doc["geometry"]["shoulder_origin_in_base_m"] == pytest.approx([0.,.15,0.])
    for path in doc["paths"].values():
        assert path["worst"]["moving_ground_original"]["margin_m"] < 0
        assert path["raised_kinematic_pedestal_screen_passes"]
        assert path["raised_moving_ground_margin_m"] == pytest.approx(.03816385227525516)
        assert not path["raised_cad_stock_self_separated"]
    assert doc["endpoints"]["clean_tracked"]["translated_goal_error_m"] < m.fb.GOAL_TOL_M
    assert doc["endpoints"]["clean_tracked"]["fixed_goal_error_m"] > m.fb.GOAL_TOL_M
