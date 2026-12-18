import pytest

from projects.manipulator import embodiment_fixture_oracle as pilot
from projects.manipulator.embodiment_fixture_replay import score


def test_paired_cartesian_scoring_matches_original_at_same_ticks():
    arm,task,design = pilot.inputs("candidate",pilot.TASK)
    run = dict(control_trace=[dict(update=tick*2-1,plant_steps=2,qd_rad_s=[0.]*6,
                                   q_rad=design["waypoints"][min(tick//8,12)]["q_rad"])
                              for tick in range(1,97)])
    old = score(arm,task,design,run)
    new = pilot.score_transfer(arm,task,design,run)
    assert new == {k:old[k] for k in new}


def test_known_mass_diagnostic_controls_and_truncated_result(monkeypatch):
    def stopped(arm,design,subdivisions,limit,**options):
        assert options["initial_model_payload_kg"] == options["actual_payload_kg"] == .55
        assert options["observation_delay_updates"] == 1 and options["predictor"] is pilot.predict
        assert options["plant_substeps"] == 2 and subdivisions == 16
        return dict(control_trace=[],status="sampled_joint_travel_violation",clip_steps=[0]*6,
                    stop_joints=["j2_shoulder"],elapsed_s=.005,peak_requested_nm=[0.]*6)
    monkeypatch.setattr(pilot,"replay",stopped)
    outcome = pilot.case("baseline")
    assert outcome["oracle"]["at_2s"] is None and all(v is None for v in outcome["nominal_minus_oracle"].values())


@pytest.mark.parametrize("invalid",[-.1,float("nan")])
def test_invalid_initial_model(invalid):
    with pytest.raises(ValueError,match="Initial controller payload"):
        pilot.replay(None,None,16,10.,initial_model_payload_kg=invalid)
