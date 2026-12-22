import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_wrench_torque as module


def test_virtual_work_at_offset_against_six_independent_fk_perturbations():
    _, arm = module.archive.origin.prior.arms()
    q = np.array([.12, -.32, .56, .18, -.23, .41])
    f, c, r = np.array([[.3, -1., .6], [.05, -.04, .09], [.03, -.01, .02]])
    rotation = forward_kinematics(arm, q).tool[:3, :3]
    expected = []
    h = 1e-6
    for dq in np.eye(6) * h:
        plus, minus = [forward_kinematics(arm, x).tool for x in (q+dq, q-dq)]
        dp = ((plus-minus) @ np.r_[r, 1])[:3] / (2*h)
        spin = ((plus-minus)[:3, :3] / (2*h)) @ rotation.T
        omega = np.array([spin[2, 1], spin[0, 2], spin[1, 0]])
        expected.append(dp @ (rotation @ f) + omega @ (rotation @ c))
    np.testing.assert_allclose(module.external_torque(arm, q, f, c, r), expected, atol=2e-10, rtol=0)
    with pytest.raises(ValueError):
        module.external_torque(arm, q, f, c, r, frame="base")


def test_paired_archive_equilibrium_and_limits():
    report = module.study([3.] * 6)
    assert len(report["sources"]) == 2
    assert {(c["wall_mm"], c["policy"]) for c in report["cases"]} == {
        (w, p) for w in (2, 3) for p in ("teacher", "clone")}
    for case in report["cases"]:
        assert len(case["samples"]) == 4
        for row in case["samples"]:
            t = row["torques"]
            np.testing.assert_allclose(np.add(t["required_hold_nm"], t["external_nm"]), t["zero_wrench_hold_nm"], atol=1e-14)
            margin = 3 - np.abs(t["required_hold_nm"])
            np.testing.assert_allclose(t["margin_nm"], margin)
            assert t["within_limits"] == all(margin >= 0)
    with pytest.raises(ValueError):
        module.study([float("nan")] * 6)
