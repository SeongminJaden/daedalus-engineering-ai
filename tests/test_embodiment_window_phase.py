import pytest
from projects.manipulator import embodiment_window_phase as pilot
from projects.manipulator.embodiment_encoder_origin import STEP


@pytest.mark.parametrize("role",["candidate","baseline"])
def test_shift_only_velocity_at_existing_window_boundary(monkeypatch,role):
    def inspect(selected,case,fit,measure):
        assert selected==role and case["role"]==role
        assert fit==pilot.shifted_source()[role]["fit"]
        rows = [dict(q_rad=[.6*STEP],qd_rad_s=[.001],applied_nm=[.012])]
        row, = measure(rows)
        assert row["q_rad"]==pytest.approx([STEP])
        assert row["qd_rad_s"]==pytest.approx([.005])
        assert row["applied_nm"]==rows[0]["applied_nm"]
    monkeypatch.setattr(pilot,"evaluate_window",inspect)
    pilot.shifted(role)


def test_completed_failure_and_unassessed_paths_remain_distinct():
    zero = pilot.archive("embodiment-history-window-v1.json",pilot.ZERO_LONG_SHA256)
    short = pilot.archive("embodiment-phase-dwell-v1.json",pilot.PHASE_SHA256)
    baseline = next(r for r in short["comparison"] if r["role"]=="candidate" and r["velocity_phase"]==0.)
    actual = zero["cases"][0]
    cell = pilot.compare_cell(0.,baseline,actual)
    assert cell["verified_pair"] and not cell["control"]["passed_sampled_task"] and cell["passed_48"]
    with pytest.raises(ValueError):
        pilot.compare_cell(.5,baseline,actual)
    failed = dict(actual,status="sampled_joint_travel_violation",samples=[],stop_joints=["j2"])
    c = pilot.compare_cell(0.,baseline,failed)
    assert not c["passed_48"] and c["at_4s_48"] is None and c["terminal_position_change_m"] is None
    unavailable = dict(actual,longer_fit=dict(status="insufficient_history",mass_kg=None))
    assert not pilot.compare_cell(0.,baseline,unavailable)["verified_pair"]
