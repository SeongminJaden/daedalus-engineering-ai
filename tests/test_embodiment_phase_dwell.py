import pytest
from projects.manipulator import embodiment_hold_dwell as protocol

from projects.manipulator import embodiment_phase_dwell as pilot


@pytest.mark.parametrize("role",pilot.ROLES)
def test_replay_assigns_unshifted_fit_and_preserves_failed_case(monkeypatch,role):
    original = pilot.source()[role]
    def fake(arm,design,sub,limit,**kwargs):
        assert design["design_sha256"]==original["design_sha256"]
        assert kwargs["terminal_hold_updates"]==192
        assert kwargs["hold_model_payload_kg"]==original["estimation"]["mass_kg"]
        return dict(control_trace=[],status="sampled_joint_travel_violation",stop_joints=["shoulder"],
                    elapsed_s=.25,peak_requested_nm=[11.]*6,clip_steps=[1]*6)
    monkeypatch.setattr(protocol,"replay",fake)
    row = pilot.phase_summary(pilot.unshifted(role),0.)
    assert row["at_4s"] is None and not row["passed_sampled_task"]
    assert row["status"]=="sampled_joint_travel_violation"
    assert row["stop_joints"]==["shoulder"] and row["minimum_torque_margin_nm"]==-1.


def test_task_entry_and_terminal_residence_are_independent():
    samples = [dict(tick=t,position_norm_m=.0004,speed_m_s=.0008) for t in range(96,193)]
    samples[-1]["position_norm_m"]=.0006
    case = dict(samples=samples,criterion=protocol.dwell(samples),transfer_matches_archive=True,
                first_hold_second_matches_archive=True,role="candidate",mass_kg=.55,status="completed",
                minimum_torque_margin_nm=1.,clip_counts=[0]*6,stop_joints=[])
    s = pilot.phase_summary(case,0.)
    assert s["passed_sampled_task"] and not s["criterion"]["last_sample_finishes_dwell"]
    assert s["at_4s"]==samples[-1]
    case["first_hold_second_matches_archive"]=False
    assert not pilot.phase_summary(case,0.)["passed_sampled_task"]


def test_best_window_needs_consecutive_speed_eligible_samples():
    from scripts.plot_phase_dwell import best_window
    rows = [dict(tick=i, time_s=i/48, position_norm_m=.001/(i+1), speed_m_s=.0005)
            for i in range(14)]
    assert best_window(rows, 12, .001) == (.0005, 1/48)
    rows[-1]["speed_m_s"] = .002
    assert best_window(rows, 12, .001) == (.001, 0.)
    assert best_window(rows[:6]+rows[7:], 12, .001) is None


def test_absent_final_tick_is_not_a_completed_task():
    samples = [dict(tick=t,position_norm_m=.0004,speed_m_s=.0008) for t in range(96,191)]
    case = dict(samples=samples,criterion=protocol.dwell(samples),transfer_matches_archive=True,
                first_hold_second_matches_archive=True,role="candidate",mass_kg=.55,status="completed",
                minimum_torque_margin_nm=1.,clip_counts=[0]*6,stop_joints=[])
    assert not pilot.phase_summary(case,0.)["passed_sampled_task"]
