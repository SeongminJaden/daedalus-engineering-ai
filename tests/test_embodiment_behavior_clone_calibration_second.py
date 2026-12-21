import json
import pytest
from projects.manipulator import embodiment_behavior_clone_calibration_second as m


def archive():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibration-second-v1.json").read_text())
    m.fb.bc.verify(d)
    return d


def test_handoff_to_frozen_second_leg():
    d=archive()
    parent=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    observed=parent["cases"]["matched"]["poses"][30]
    for field in ("position_error_m","tcp_speed_m_s"):
        assert d["handoff"][field]==observed[field]
    leg=d["second_leg"]["trace"]
    assert len(leg)==52 and len(d["hold_extension"]["trace"])==9
    assert leg[0]["speed_m_s"]==pytest.approx(d["handoff"]["tcp_speed_m_s"])
    assert leg[0]["speed_m_s"]>0
    assert leg[-1]["speed_m_s"]==d["final_hold"]["trace"][0]["speed_m_s"]
    assert d["stale_status"]=="unreached" and parent["cases"]["stale"]["first_end_ticks"]["combined"] is None


def test_matched_final_dwell_and_total_time():
    d=archive()
    check=d["final_verification"]
    assert check["eligible"] and check["terminal_position_error_m"]<=.0005 and check["terminal_speed_m_s"]<=.001
    assert d["elapsed_to_final_release_s"]==(82+30+51+check["first_confirmed_tick"])/48
    assert d["direct_elapsed_to_final_release_s"]==(96+40)/48
    for phase in ("hold_extension","second_leg","final_hold"):
        assert d[phase]["clipped_updates"]==0 and d[phase]["clearance"]["observed_sampled_pass"]
