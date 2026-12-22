import json
from pathlib import Path

import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector
from projects.manipulator import embodiment_development_drive_housing as housing


def test_offset_cube_against_six_equivalent_point_masses():
    arm = housing.drive.baseline.prior.prior.model.build_arm()
    q = np.array([.31, .6, -.71, .24, .83, -.44])
    v = np.linspace(-.7, .9, 6)
    offset, edge = np.array([.012, -.009, .007]), .03
    masses = np.linspace(.4, .9, 6)
    # Six equal points at +/- edge/2 on the three axes have the same central
    # second moments as the filled cube. Use FK derivatives independent of solver Jacobians.
    offsets = offset + np.vstack((np.eye(3), -np.eye(3))) * edge/2
    def positions(config):
        pose = forward_kinematics(arm, config)
        return np.concatenate([pose.joint_origins[j.name] + offsets @ pose.link_transforms[j.parent][:3,:3].T
                               for j in arm.actuated_joints() if j.parent is not None])
    h = 2e-4
    jac = np.stack([(positions(q+h*x)-positions(q-h*x))/(2*h) for x in np.eye(6)], axis=-1)
    acceleration = (positions(q+h*v) - 2*positions(q) + positions(q-h*v))/h**2
    weights = np.repeat(masses[1:]/6, 6)
    mat, gravity, bias = housing.housing_terms(arm, q, v, masses, offset, edge)
    np.testing.assert_allclose(mat, np.einsum("a,aki,akj->ij", weights, jac, jac), atol=2e-8)
    np.testing.assert_allclose(gravity, -np.einsum("a,aki,k->i", weights, jac, gravity_vector()), atol=1e-7)
    np.testing.assert_allclose(bias, np.einsum("a,aki,ak->i", weights, jac, acceleration), atol=2e-8)
    with pytest.raises(ValueError):
        housing.simulate(arm, [], masses, offset, -.02)


def test_paired_controls_and_changed_poses():
    folder = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    result = json.loads((folder/"embodiment-development-drive-housing-v1.json").read_text())
    prior = json.loads((folder/housing.SOURCE[0]).read_text())
    case, = [c for c in prior["cases"] if c["wall_mm"] == 4]
    for key, old in (("zero_mass","zero"), ("origin_point","minimum")):
        assert result["runs"][key]["rows"] == case["runs"][old]["rows"]
    origin, point, cube = [result["runs"][key] for key in ("origin_point","offset_point","offset_cube")]
    assert origin["masses_kg"] == point["masses_kg"] == cube["masses_kg"]
    assert point["center_offset_parent_m"] == cube["center_offset_parent_m"] == [.01,0,0]
    assert len({r["trajectory_sha256"] for r in (origin,point,cube)}) == 3
    for r in (origin,point,cube):
        assert r["trajectory_sha256"] == housing.drive._digest(r["rows"])
        assert r["rows"][0] == origin["rows"][0]
        assert r["pass_ticks"] == sum(t["target_error_m"] <= .005 for t in r["rows"])
