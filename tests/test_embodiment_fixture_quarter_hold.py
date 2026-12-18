from copy import deepcopy

import pytest
from projects.manipulator import embodiment_fixture_quarter_hold as hold


def test_delayed_evidence_excludes_last_motion_update_and_post_hold_data():
    trace = [dict(update=i,start_s=i/96,end_s=(i+1)/96,plant_steps=2,q_rad=[i]*6,
                  qd_rad_s=[i/96]*6,applied_nm=[.1]*6) for i in range(200)]
    recorded = hold.delayed_hold_evidence(trace)
    assert recorded["last_observation_s"] == 191/96 and recorded["first_observation_s"] == 143/96
    assert recorded["observation_count"] == 49
    assert hold.delayed_hold_evidence(trace[:191]) is None
    trace[191]["applied_nm"][0] = 10.
    assert hold.delayed_hold_evidence(trace) == recorded
    trace[190]["applied_nm"][0] = 10.
    assert hold.delayed_hold_evidence(trace)["raw_history_sha256"] != recorded["raw_history_sha256"]
    trace[190]["plant_steps"] = 1
    with pytest.raises(ValueError,match="complete"):
        hold.delayed_hold_evidence(trace)


def test_transfer_digest_and_signed_terminal_error_verified():
    prior = hold.source()["cases"][0]
    fit,score = deepcopy(prior["fit"]),deepcopy(prior["early"])
    hold.verify(prior,fit,score)
    fit["raw_history_sha256"] = "changed"
    with pytest.raises(ValueError,match="evidence"):
        hold.verify(prior,fit,score)
    score["at_2s"]["position_base_m"][0] *= -1
    with pytest.raises(ValueError,match="scores"):
        hold.verify(prior,prior["fit"],score)
