import numpy as np
import pytest
from core.assembly import position_jacobian
from projects.manipulator import embodiment_cartesian_action_step as adapter


def apply(arm, q, action, cap=1., contract=adapter.ACTION):
    return adapter.step(arm, q, action, contract=contract, damping_m_per_rad=.01, step_limit_rad=cap)


def test_independent_svd_solution_and_singular_unreachable_direction():
    arm = adapter.build_arm()
    q = np.asarray(adapter.SEED)
    action = np.array([.0003, -.0002, .0001])
    u, s, vh = np.linalg.svd(position_jacobian(arm, q), full_matrices=False)
    expected = vh.T @ ((s/(s*s+.01**2)) * (u.T @ action))
    np.testing.assert_allclose(apply(arm, q, action)["delta_q_rad"], expected, atol=1e-13)
    q = np.zeros(6)
    u, _, _ = np.linalg.svd(position_jacobian(arm, q))
    lost = u[:, -1] * .01
    row = apply(arm, q, lost)
    assert row["rank"] < 3 and row["condition_number"] is None
    np.testing.assert_allclose(row["fk_residual_m"], lost, atol=1e-12)
    with pytest.raises(ValueError):
        apply(arm, q, action, contract={**adapter.ACTION, "frame": "tool"})
    with pytest.raises(ValueError):
        apply(arm, q, [float("nan"), 0., 0.])


def test_development_rows_are_paired_and_step_norm_is_bounded():
    result = adapter.study()
    assert len(result["rows"]) == 12
    for i in range(4):
        cells = [r for r in result["rows"] if r["sample"] == i]
        assert len({r["pair_id"] for r in cells}) == 1
        assert len({r["design_sha256"] for r in cells}) == 3
        assert len({tuple(r["delta_q_rad"]) for r in cells}) == 3
        for r in cells:
            assert np.linalg.norm(r["delta_q_rad"]) <= .2 + 1e-14
            np.testing.assert_allclose(np.subtract(r["action_m"], r["actual_delta_m"]), r["fk_residual_m"])
