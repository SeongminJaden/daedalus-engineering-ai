import pytest
from projects.manipulator import embodiment_hold_dwell as pilot


def sample(tick,position=.0005,speed=.001):
    return dict(tick=tick,position_norm_m=position,speed_m_s=speed)


def test_brief_first_entry_then_full_dwell_exact_threshold_and_exit():
    rows = [sample(96),sample(97,speed=.001001)]+[sample(i) for i in range(98,111)]
    early = pilot.dwell(rows[:-1])
    assert early["first_entry_s"]==2. and not early["ever_qualified"]
    result = pilot.dwell(rows+[sample(111,position=.000501)])
    assert result["first_qualifying_interval_start_s"]==98/48
    assert result["first_confirmed_s"]==110/48
    assert result["longest_observed_residence_s"]==.25
    assert result["observed_exits_after_confirmation_s"]==[111/48]
    assert not result["last_sample_finishes_dwell"]


def test_missing_tick_and_empty_trace_retain_failure():
    missing = [sample(i) for i in range(96,109) if i!=102]
    for rows in (missing,[],[sample(96,speed=.1),sample(97,position=.5)]):
        result = pilot.dwell(rows)
        assert not result["ever_qualified"]
        assert result["first_confirmed_s"] is None
        assert not result["last_sample_finishes_dwell"]
    with pytest.raises(ValueError,match="strictly increase"):
        pilot.dwell([sample(97),sample(97)])


@pytest.mark.parametrize("role",pilot.ROLES)
def test_expected_input_and_absent_dwell_on_transfer_failure(monkeypatch,role):
    prior = pilot.source()[role]
    def abort(arm,design,sub,limit,**kwargs):
        assert kwargs["terminal_hold_updates"]==192
        assert kwargs["hold_model_payload_kg"]==prior["fit"]["mass_kg"]
        return dict(status="sampled_joint_travel_violation",elapsed_s=1/192,clip_steps=[0]*6,
                    peak_requested_nm=[1.]*6,stop_joints=["shoulder"],control_trace=[])
    monkeypatch.setattr(pilot,"replay",abort)
    record = pilot.case(role)
    assert record["stop_joints"]==["shoulder"] and record["samples"]==[]
    assert not record["criterion"]["ever_qualified"] and not record["first_hold_second_matches_archive"]
