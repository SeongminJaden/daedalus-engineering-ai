import pytest
from projects.manipulator import embodiment_independent_point_transfer as m


def test_point_order_cannot_influence_action_or_solver_seed():
    forward,reverse = m.study(),m.study(reversed(m.POINTS))
    assert forward["dataset_sha256"] == reverse["dataset_sha256"]
    def indexed(report):
        return {(r["design_sha256"],r["target_id"]):r for r in report["rows"]}
    assert indexed(forward) == indexed(reverse)
    for wall in (-.02,0.):
        rows = [r for r in forward["rows"] if r["forearm_change_m"]==wall]
        assert len({tuple(r["seed_q_rad"]) for r in rows}) == 1
        assert all(r["clone"]["within_1mm"] and r["direct_ik"]["success"] for r in rows[:3])
        assert rows[-1]["clone"] is None and not rows[-1]["direct_ik"]["success"]


def test_training_site_and_duplicate_rejected():
    for bad in (tuple(m.START),m.POINTS[1]):
        with pytest.raises(ValueError,match="disjoint"):
            m.study([bad,*m.POINTS[1:]])
