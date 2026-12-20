import json

import numpy as np
import pytest
from scipy.interpolate import CubicHermiteSpline

from projects.manipulator import embodiment_transfer_qualification as q


def test_frozen_paths_and_dense_extrema():
    d = q.study()
    archive = q.fixture.ROOT / "embodiment-transfer-qualification-v1.json"
    saved = json.loads(archive.read_bytes())
    assert [r["task_sha256"] for r in d["tasks"]] == [r["task_sha256"] for r in saved["tasks"]]
    assert d["kinematically_eligible_cases"] == d["assigned_cases"] == 24
    assert d["excluded_cases"] == d["controller_cases_executed"] == 0
    for row, old in zip(d["tasks"], saved["tasks"], strict=True):
        assert row["kinematics"]["status"] == old["kinematics"]["status"] == "pass"
        assert row["solved_knots"] == 13
        assert all(k["position_error_m"] <= 1e-7 and k["orientation_error_rad"] <= 1e-7 for k in row["waypoints"])
        knots = np.array([k["q_rad"] for k in row["waypoints"]])
        np.testing.assert_allclose(knots, [k["q_rad"] for k in old["waypoints"]], atol=1e-8, rtol=0)
        times = np.linspace(0, 2, 13)
        velocity = np.gradient(knots, times, axis=0)
        velocity[[0,-1]] = 0
        spline = CubicHermiteSpline(times, knots, velocity)
        dense = np.linspace(0, 2, 12001)
        for axis, joint in enumerate(row["kinematics"]["joints"]):
            assert np.max(np.abs(spline(dense, 1)[:,axis])) == pytest.approx(joint["speed_rad_s"], abs=1e-6)
            assert np.max(np.abs(spline(dense, 2)[:,axis])) <= joint["acceleration_rad_s2"] + 1e-12


def test_local_ik_exclusion_retains_assignments(monkeypatch):
    m, p = q.assets()
    def failed(_arm, targets):
        return [dict(index=r["index"], solved=False) for r in targets]
    monkeypatch.setattr(q, "solve_path", failed)
    result = q.qualify(None, m["tasks"][0], m["reference"], p["qualification"], p["evaluation_cells_per_target"])
    assert result["excluded_cases"] == result["assigned_cases"] == 12
    assert result["kinematically_eligible_cases"] == 0
    assert result["exclusion_reason"] == "unresolved_ik"
    assert result["kinematics"]["failed_waypoints"] == list(range(13))
    assert not result["kinematics"]["joints"]


def test_task_change_is_rejected():
    m,p = q.assets()
    m["tasks"][0]["finish"]["extrinsic_xyz_deg"][0] += .1
    with pytest.raises(ValueError, match="identity"):
        q.qualify(None,m["tasks"][0],m["reference"],p["qualification"],p["evaluation_cells_per_target"])
