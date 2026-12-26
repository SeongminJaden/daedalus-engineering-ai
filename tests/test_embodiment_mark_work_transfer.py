from copy import deepcopy
from hashlib import sha256

import pytest

from projects.manipulator import embodiment_mark_work_transfer as study


def test_interval_work_uses_applied_torque_and_achieved_positions():
    trace = [dict(tick=i, time_s=i / 32, q_rad=[i % 2, 2*i, 0, 0, 0, 0],
                  command=dict(applied_nm=[2, -1, 0, 0, 0, 0], requested_nm=[10]*6)) for i in range(17)]
    trace[-1]["command"] = None
    result = study.joint_work(trace)
    assert result["joint_positive_interval_work_j"][:2] == [16, 0]
    assert result["joint_negative_interval_work_j"][:2] == [-16, -32]
    assert result[study.OBJECTIVE] == 64
    assert result["net_work_j"] == -32
    trace[2]["time_s"] = 0.05
    with pytest.raises(ValueError, match="clock"):
        study.joint_work(trace)


def test_sealed_development_choice_and_censored_transfer():
    result = study.audit()
    assert result["development"]["selected"] == "4.0"
    assert result["decision_sha256"] == study.tray.digest(result["development"])
    score = result["evaluation"]
    assert score["observed_oracle"] == "4.1"
    assert score["selected_status"] == "ineligible"
    assert score["feasible_regret_j"] is None
    assert "stress_pa" in score["candidates"]["4.0"]["score"]["failures"]
    data = study.tray.dataset.prior.encoded(result).encode()
    assert sha256(data).hexdigest() == "93d561d220d54e6a65f086d7ad7458287d56ee79ce85e6fb5008dbf64c91e309"


def test_missing_cost_excludes_candidate_and_modified_trace_refused():
    scores = deepcopy(study.read(study.reed.PINS))
    for row in scores.values():
        row["work"] = None
    assert study.choice(scores) is None
    filename, sha = study.reed.PINS["4.0"]
    source = study.tray.dataset.pinned(study.tray.dataset.ROOT / filename, sha)
    source["legs"][0]["run"]["trace"][0]["command"]["applied_nm"][2] += .01
    with pytest.raises(ValueError, match="Trace identity"):
        study.assess(source)
