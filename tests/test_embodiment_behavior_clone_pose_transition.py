import itertools
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_pose_transition as m


def test_ground_support_projection_matches_transformed_corners():
    _, _, pair, _, _, plant, _ = m.design.previous.matched.inputs()
    names = [j.child for j in plant.actuated_joints()]
    shapes, pedestal = m.boxes(plant, pair["policies"]["learned"]["knots"][0]["q_rad"], names)
    for shape in (*shapes.values(), pedestal):
        c, r, h = shape
        ys = [(c + r @ (h * signs))[1] for signs in itertools.product([-1, 1], repeat=3)]
        assert m.ground_gap(shape) == pytest.approx(min(ys), abs=1e-15)
    assert m.ground_gap(pedestal) == pytest.approx(0.)
    assert m.ground_gap(shapes["upper_arm"]) < 0.


def test_reproduces_both_failures_and_geometry_control():
    archived = json.loads((m.design.fb.bc.ROOT/"embodiment-behavior-clone-pose-transition-v1.json").read_text())
    m.design.fb.bc.verify(archived)
    assert m.study() == archived
    neg, pos = (archived["cases"][name] for name in ("selected_negative", "mirrored_positive"))
    assert neg["end_shoulder_sensitivity_nm_per_kg"] == pytest.approx(pos["end_shoulder_sensitivity_nm_per_kg"])
    for case in (neg, pos):
        assert not case["passes_primary"]
        assert case["first_failed_samples"]["ground_m"]["tick"] == 0
        assert case["worst"]["self_stock_m"]["status"] == "envelope_overlap"
        assert case["worst"]["self_pedestal_m"]["margin"] > 0
        assert case["worst"]["torque_nm"]["margin"] > 0
        assert case["minimum_continuous_travel_margin_rad"] > 0
    assert neg["worst"]["ground_m"]["margin"] < -0.4
    assert pos["worst"]["ground_m"]["tick"] == 0
