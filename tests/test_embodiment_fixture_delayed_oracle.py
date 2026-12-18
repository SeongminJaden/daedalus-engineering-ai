import pytest

from projects.manipulator import embodiment_fixture_delayed_oracle as pilot


def test_only_matched_history_and_tick_permit_oracle():
    rows = [dict(start_s=max(0,i-1)/96,end_s=i/96,q_rad=[0.]*6,qd_rad_s=[0.]*6,
                 applied_nm=None if i == 0 else [1.]*6) for i in range(49)]
    fit = dict(update_index=49,update_s=49/96,raw_history_sha256=pilot.history_digest(rows))
    assert pilot.verify_evidence(rows,fit) == fit["raw_history_sha256"]
    with pytest.raises(ValueError,match="tick"):
        pilot.verify_evidence(rows,dict(fit,update_index=48))
    rows[48]["applied_nm"][0] += .001
    with pytest.raises(ValueError,match="history differs"):
        pilot.verify_evidence(rows,fit)


def test_intervention_not_reached_preserves_failure(monkeypatch):
    def stop(arm,design,subdivisions,limit,**settings):
        assert settings["initial_model_payload_kg"] == .5
        assert settings["early_payload_update"][0] == 48 and settings["actual_payload_kg"] == .55
        return dict(control_trace=[],status="sampled_joint_travel_violation",elapsed_s=.005,
                    clip_steps=[0]*6,peak_requested_nm=[0.]*6,stop_joints=["j2_shoulder"])
    monkeypatch.setattr(pilot,"replay",stop)
    case = pilot.case("candidate")
    assert case["verified_preupdate_history_sha256"] is None and case["paired_differences"] is None
    assert case["delayed_oracle"]["at_2s"] is None


def test_causal_archive_digest(monkeypatch):
    monkeypatch.setattr(pilot,"EARLY_SHA256","wrong")
    with pytest.raises(ValueError,match="digest"):
        pilot.source()
