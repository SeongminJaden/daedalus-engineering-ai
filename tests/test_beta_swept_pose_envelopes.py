import json
from pathlib import Path

import numpy as np
import pytest

from scripts import audit_app_gripper_pose_envelope as pose
from scripts.audit_web_pin_swept_bounds import audit, segment_minimum

DOCS = Path("docs/physical_ai")
BOX = np.array([[0., 0., 0.], [1., 1., 1.]])


def test_swept_bound_detects_interior_overlap():
    gap, t = segment_minimum(BOX, BOX, [-3, 0, 0], [3, 0, 0])
    assert gap == 0 and 0 < t < 1


def test_swept_bound_matches_dense_diagonal():
    a, b = np.array([-3., 2., 0.]), np.array([2., 3., 0.])
    gap, t = segment_minimum(BOX, BOX, a, b)
    ts = np.linspace(0, 1, 10001)[:, None]
    offsets = a + ts * (b-a)
    dense = np.linalg.norm(np.maximum(np.abs(offsets)-1, 0), axis=1).min()
    assert 0 < t < 1
    assert gap <= dense + 1e-12 and dense-gap < 1e-6


def test_registered_bounds_and_pose_brackets():
    web = audit()
    app = pose.audit()
    assert web == json.loads((DOCS / "web-pin-swept-bounds-v1.json").read_text())
    assert web["minimum_lower_bound_mm"] == pytest.approx(38)
    assert app == json.loads((DOCS / "app-gripper-pose-envelope-v1.json").read_text())
    for limits in app["limits"].values():
        for bracket in limits.values():
            assert bracket["passing_deg"] < bracket["failing_deg"]
            assert bracket["failing_deg"] - bracket["passing_deg"] < 1e-8


def test_pose_boundary_preserves_unresolved_and_unbounded_cases():
    assert pose.boundary(lambda _: -1, 0, 1)["passing_deg"] is None
    assert pose.boundary(lambda _: 1, 0, 1)["failing_deg"] is None
    with pytest.raises(ValueError):
        segment_minimum(BOX, BOX, [float("nan"), 0, 0], [0, 0, 0])
