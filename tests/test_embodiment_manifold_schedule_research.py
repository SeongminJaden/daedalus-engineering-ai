import json
from copy import deepcopy

import numpy as np

from projects.manipulator import embodiment_manifold_schedule_research as study


def archived():
    return json.loads(study.ARCHIVE.read_bytes())


def test_complete_regeneration():
    raw = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    assert raw.encode() == study.ARCHIVE.read_bytes()


def test_feedback_and_exit_evidence():
    d = archived()
    slow = study.pin(study.ARCHIVE.with_name("embodiment-spacer-payload-20tick-v1.json"), study.parent.SLOW_SHA)
    assert d["development_goals_mm"] == slow["goals_mm"]
    for wall, saved in d["new_exit_evidence"].items():
        entry, original_exit = slow["outcomes"][wall]["legs"]
        first, last = saved["exit_run"]["trace"][0], saved["exit_run"]["trace"][-1]
        for key in ("q_rad", "qd_rad_s", "reference_q_rad"):
            np.testing.assert_array_equal(first[key], entry["run"]["trace"][-1][key])
        assert saved["policy_sha256"] == study.digest(original_exit["policy"])
        assert last["time_s"] == 12/32
        phase = d["development_options"][wall + "/20-12"]["loads"]["200"]["mark_2"]
        assert phase["trace_sha256"] == study.digest(saved["exit_run"]["trace"])
        assert phase["metrics"]["stress_pa"] > study.CAPS["stress_pa"]
        assert phase["failed_gates"] == []


def test_decision_is_development_only_and_missing_data_blocks_choice():
    d = archived()
    options = d["development_options"]
    assert study.seal(options) == d["receipt"]
    chosen = d["receipt"]["body"]["decision"]["choice"]
    assert chosen == "4.0/16-16"
    assert d["transfer"]["choice"] == chosen
    assert d["transfer"]["score"]["failed"] == ["stress_pa"]
    missing = deepcopy(options)
    del missing[chosen]["loads"]["200"]["hold"]
    decision = study.seal(missing)["body"]["decision"]
    assert decision["choice"] is None and decision["scores"][chosen]["status"] == "unknown"
