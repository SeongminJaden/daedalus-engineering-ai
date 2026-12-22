import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_development_drive_feedback as drive


def test_mass_balance_and_zero_control():
    model = drive.baseline.prior.prior.model
    arm = model.build_arm()
    q = np.array([.1, .5, -.7, .2, .4, -.1])
    v = np.linspace(-.2, .2, 6)
    desired = np.linspace(-1., 1., 6)
    tau = drive.plant.torque(arm, q, v, desired, None, delta=0., payload_kg=.25)
    zero = drive.plant_solver([0.]*6)(arm, q, v, tau, 2700.)
    np.testing.assert_allclose(zero, desired, atol=1e-9)
    inertia = np.linspace(.001, .006, 6)
    solve = drive.plant_solver(inertia)
    assert np.max(abs(solve(arm, q, v, tau, 2700.) - zero)) > .01
    np.testing.assert_allclose(solve(arm, q, v, tau + inertia*desired, 2700.), desired, atol=1e-9)
    with pytest.raises(ValueError):
        drive.plant_solver([-.1]*6)


def test_verified_trajectory_controls():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-development-drive-feedback-v1.json"
    result = json.loads(path.read_text())
    load = drive.baseline.prior.prior.geom.task.postures.prior.load
    old = load(*drive.fixed.screen.geometry.SOURCE)
    assert [c["wall_mm"] for c in result["cases"]] == [2, 3, 4]
    for case, archived in zip(result["cases"], old["cases"], strict=True):
        runs = case["runs"]
        original, = [r for r in archived["runs"] if r["plant_hz"] == 400]
        assert runs["zero"]["rows"] == original["rows"]
        for variant in ("minimum", "maximum"):
            changed = runs[variant]
            assert changed["rows"][0] == original["rows"][0]
            assert changed["rows"][-1]["q_rad"] != original["rows"][-1]["q_rad"]
            assert changed["pass_ticks"] == (28 if variant == "minimum" else 2)
            assert changed["clipped_commands"] == 0 and changed["completed"]
            assert drive._digest(changed["rows"]) == changed["trajectory_sha256"]
            assert changed["pass_ticks"] == sum(r["target_error_m"] <= .005 for r in changed["rows"])
            assert all(abs(t) <= 10 for r in changed["rows"] if r["command"] for t in r["command"]["applied_nm"])
