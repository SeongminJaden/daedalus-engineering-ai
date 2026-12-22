import json
from pathlib import Path

import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector

from projects.manipulator import embodiment_development_drive_body as body


def test_origin_point_mass_energy_gravity_and_acceleration():
    arm = body.drive.baseline.prior.prior.model.build_arm()
    q = np.array([.3, .7, -.5, .2, .6, -.1])
    v = np.linspace(-.4, .7, 6)
    masses = np.array([1., 2., .3, .6, 1.2, .7])
    matrix, gravity, bias = body.point_terms(arm, q, v, masses)
    def positions(config):
        pose = forward_kinematics(arm, config)
        return np.array([pose.joint_origins[j.name] for j in arm.actuated_joints()])
    h = 2e-4
    jac = np.stack([(positions(q+h*axis)-positions(q-h*axis))/(2*h) for axis in np.eye(6)], axis=-1)
    accel = (positions(q+h*v)-2*positions(q)+positions(q-h*v))/h**2
    np.testing.assert_allclose(matrix, np.einsum("a,aki,akj->ij", masses, jac, jac), atol=2e-8)
    np.testing.assert_allclose(gravity, -np.einsum("a,aki,k->i", masses, jac, gravity_vector()), atol=1e-7)
    np.testing.assert_allclose(bias, np.einsum("a,aki,ak->i", masses, jac, accel), atol=2e-8)
    np.testing.assert_equal(body.point_terms(arm, q, v, [4.,0,0,0,0,0])[0], np.zeros((6, 6)))
    with pytest.raises(ValueError):
        body.body_solver([-1.]*6)


def test_unchanged_original_and_retained_failures():
    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    output = json.loads((data / "embodiment-development-drive-body-v1.json").read_text())
    old = body.drive.baseline.prior.prior.geom.task.postures.prior.load(*body.screen.geometry.SOURCE)
    assert [c["wall_mm"] for c in output["cases"]] == [2,3,4]
    for case, control in zip(output["cases"], old["cases"], strict=True):
        original, = [r for r in control["runs"] if r["plant_hz"] == 400]
        assert case["runs"]["zero"]["rows"] == original["rows"]
        for key in ("minimum", "maximum"):
            run = case["runs"][key]
            assert run["rows"][0] == original["rows"][0]
            assert run["trajectory_sha256"] == body.drive._digest(run["rows"])
            assert run["pass_ticks"] == sum(r["target_error_m"] <= .005 for r in run["rows"])
            assert run["pass_ticks"] < 28
            assert run["completed"] == (run["failure"] is None)
            assert run["clipped_commands"] == sum(r["command"]["clipped"] for r in run["rows"] if r["command"])


def test_default_integrator_matches_explicit_zero_body_on_moving_prefix():
    prior = body.drive.baseline.prior
    load = prior.prior.geom.task.postures.prior.load
    old = load(*body.screen.geometry.SOURCE)["cases"][0]
    ref = next(c["rollout"] for c in load(*prior.payload.basis.SOURCE)["cases"] if c["design_sha256"] == old["design_sha256"])
    arm = prior.replay.screen.section_arm(prior.prior.model._changed_forearm_length(prior.prior.model.build_arm(), -.02),
                                           (50, 70, old["wall_mm"]))
    expected = next(r for r in old["runs"] if r["plant_hz"] == 400)["rows"][:3]
    default = body.drive.simulate(arm, ref[:3], [0.]*6)
    assert default["rows"] == [*expected[:2], {**expected[2], "command": None}]
    assert default["rows"][-1]["v_rad_s"] != default["rows"][0]["v_rad_s"]
