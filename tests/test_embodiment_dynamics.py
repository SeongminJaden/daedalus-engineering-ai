from pathlib import Path

import numpy as np
import pytest

from projects.manipulator.embodiment_dynamics import _derivatives, dynamics_rows


DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
ARGS = (DATA/"embodiment-policy-v1.json",DATA/"embodiment-return-v1.json")


def test_unequal_spacing_recovers_known_quadratic():
    samples = [dict(q_rad=[t*t+3*t],elapsed_step_s=h) for t,h in ((0,0),(.2,.2),(.7,.5))]
    qd,qdd = _derivatives(*samples)
    assert qd==pytest.approx([3.4]) and qdd==pytest.approx([2.])


def test_dynamics_uses_actual_sites_and_separate_ratings():
    records = list(dynamics_rows(*ARGS,speeds=(4.,)*6,dynamic_limits=(5.,)*6))
    assert len(records)==len({r["row_id"] for r in records})==75
    ends = [r for r in records if r["dynamic_passes"] is None]
    assert len(ends)==6 and {r["step"] for r in ends}=={0,24}
    interior = [r for r in records if r["dynamic_torque_nm"] is not None]
    assert all(r["static_passes"] for r in records)
    assert any(not r["dynamic_passes"] for r in interior)
    for row in interior:
        assert row["dynamic_passes"]==(min(row["dynamic_headroom_nm"])>=0)
        if np.allclose(row["qd_rad_s"],0) and np.allclose(row["qdd_rad_s2"],0):
            assert row["dynamic_torque_nm"]==pytest.approx(row["static_holding_torque_nm"])
    with pytest.raises(ValueError):
        next(dynamics_rows(*ARGS,dynamic_limits=(0.,)*6))


def test_update_period_changes_the_sampled_screen():
    from projects.manipulator.embodiment_dynamics import summaries
    coarse, fine = [list(summaries(dynamics_rows(*ARGS,dt=dt,speeds=(4.,)*6))) for dt in (.1,.05)]
    assert [s["exceedances"] for s in coarse]==[0,0,0]
    assert [s["exceedances"] for s in fine]==[0,1,2]
    assert all(s["unassessed"]==2 and s["static_max_nm"]<4 for s in coarse+fine)
    for a,b in zip(coarse,fine,strict=True):
        assert a["source_run_id"]!=b["source_run_id"]
        assert a["peak_row"]["design_sha256"]==b["peak_row"]["design_sha256"]


def test_matched_acceleration_summary_preserves_tracking_failures():
    from projects.manipulator.embodiment_dynamics import summaries
    runs = list(summaries(dynamics_rows(*ARGS,speeds=(4.,)*6,accelerations=(8.,)*6)))
    assert len(runs)==3
    for row in runs:
        assert row["acceleration_limits_rad_s2"]==[8.]*6
        assert row["termination_reason"]=="completed" and row["terminal_time_s"]==2.4
        assert not row["terminal_kinematic_success"] and row["terminal_error_m"]>.005
        assert row["dynamic_max_nm"]<5 and row["assessed"]==23
