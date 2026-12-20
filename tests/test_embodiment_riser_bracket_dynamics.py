import json

import numpy as np
from core.assembly import forward_kinematics, geometric_jacobian

from projects.manipulator import embodiment_riser_bracket_dynamics as model


def test_motion_against_kinetic_energy_lagrange_equations():
    fb = model.gravity.attachment.sampled.feedback
    _, _, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    bracket = fb.runner.fixture.load(model.gravity.PARENT, model.gravity.PARENT_SHA)["cases"]["nominal"]
    q = np.array([.2, .45, -.7, .1, .4, -.15])
    v = np.array([.3, -.2, .45, -.4, .8, .2])
    a = np.array([.4, .1, -.15, .8, -.7, -.3])

    def mass_matrix(p):
        fk = forward_kinematics(arm, p)
        rot = fk.tool[:3, :3]
        jac = geometric_jacobian(arm, p, fk.tool[:3,3] + rot @ bracket["center_tool_m"])
        body = rot @ bracket["inertia_at_center_tool_axes_kg_m2"] @ rot.T
        return bracket["mass_kg"]*jac[:3].T @ jac[:3] + jac[3:].T @ body @ jac[3:]

    h = 1e-5
    deriv = np.array([(mass_matrix(q+x)-mass_matrix(q-x))/(2*h) for x in h*np.eye(6)])
    expected = mass_matrix(q) @ a + np.einsum("kij,k,j->i",deriv,v,v) - .5*np.einsum("ijk,j,k->i",deriv,v,v)
    rest, linear, angular = model.increment(arm, q, v, a, bracket)
    np.testing.assert_allclose(linear+angular, expected, atol=1e-13, rtol=1e-9)
    at_rest = model.increment(arm, q, np.zeros(6), np.zeros(6), bracket)
    np.testing.assert_array_equal(at_rest[1:], 0)
    np.testing.assert_array_equal(at_rest[0], rest)
    assert rest[0] == 0 and np.max(abs(angular)) > 1e-9


def test_archive_replays_original_peaks_and_margins():
    fb = model.gravity.attachment.sampled.feedback
    source = fb.runner.fixture.load(fb.PARENT, fb.PARENT_SHA)
    archive = json.loads((fb.runner.fixture.ROOT/"embodiment-riser-bracket-dynamics-v1.json").read_text())
    assert archive["sample_count"] == source["torque"]["sites"]
    assert archive["gravity_world_m_s2"] == [0., -9.80665, 0.]
    assert archive["max_rest_gradient_error_nm"] < 1e-10
    for old in source["torque"]["joint_peaks"]:
        r = archive["by_joint"][old["joint"]]
        assert r["baseline_margin_nm"] == old["margin_nm"]
        for key in ("augmented_peak", "bracket_peak", "motion_only_peak"):
            peak = r[key]
            np.testing.assert_allclose(peak["bracket_nm"], sum(peak[k] for k in ("gravity_nm", "translation_nm", "rotation_nm")))
            np.testing.assert_allclose(peak["baseline_nm"] + peak["bracket_nm"], peak["augmented_nm"])
        assert r["augmented_margin_nm"] == old["limit_nm"] - abs(r["augmented_peak"]["augmented_nm"])
