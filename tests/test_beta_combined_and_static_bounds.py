import json
from pathlib import Path

import numpy as np
import pytest

from scripts import audit_app_gripper_combined_pose as pose
from scripts import audit_web_static_swept_bounds as swept
from scripts.audit_web_pin_swept_bounds import segment_minimum

DOCS = Path("docs/physical_ai")


def test_static_bound_matches_all_pairs_and_registered_scene():
    lo = np.array([[0., 0., 0.], [5., 1., 0.], [10., 0., 0.]])
    hi = lo + 1
    pin = np.array([[0., 0., 0.], [1., 1., 1.]])
    a, b = np.array([-3., 2., 0.]), np.array([7., 2., 0.])
    bound, (index, t), _ = swept.interval_bound(lo, hi, pin, a, b)
    expected = min(segment_minimum((l, h), pin, a, b)[0] for l, h in zip(lo, hi))
    assert bound == pytest.approx(expected)
    assert 0 <= t <= 1 and 0 <= index < len(lo)
    report = swept.audit()
    assert report == json.loads((DOCS / "web-static-swept-bounds-v1.json").read_text())
    assert report["minimum_lower_bound_mm"] == pytest.approx(2, abs=1e-5)


def test_combined_pose_and_rotation_order():
    report = pose.audit()
    assert report == json.loads((DOCS / "app-gripper-combined-pose-v1.json").read_text())
    center = report["cases"]["0.0,0.0"]
    assert center["minimum_gap_mm"] == pytest.approx(.25, abs=1e-5)
    assert center["minimum_overlap_mm"] == pytest.approx(12, abs=1e-5)
    assert all(row["passes"] for row in report["cases"].values())
    yaw, pitch, y = .05, 14.7, .125
    z, x = np.radians([yaw, pitch])
    rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
    for px, pz in pose.section_polygon(y, yaw, pitch):
        local = (rz @ rx).T @ [px, y-pose.PIVOT_Y_M, pz]
        assert abs(local[0]) == pytest.approx(pose.WIDTH_MM / 2000)
        assert abs(local[2]) == pytest.approx(pose.HEIGHT_MM / 2000)
    with pytest.raises(ValueError):
        pose.section_polygon(y, float("nan"), 0)
