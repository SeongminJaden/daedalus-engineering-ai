import copy
import json
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_clip_tower_gate_calibration
    return embodiment_clip_tower_gate_calibration


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("CLIP_TOWER_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_training_only_offsets_and_tamper_refusal(study,report):
    training = report["training"]
    model = study.fit(training)
    assert model == report["model"]
    for key,actual in study.METRICS.items():
        assert model["body"]["offsets"][key] == max([0.] + [
            r["run"][actual]-max(x[key] for x in r["forecast"]["samples"]) for r in training])
    injected = copy.deepcopy(training)
    injected[0]["split"] = "authored_evaluation"
    with pytest.raises(ValueError,match="Non-calibration"):
        study.fit(injected)
    incomplete = copy.deepcopy(training)
    incomplete[1]["run"] = None
    assert study.fit(incomplete) is None


def test_preserve_denominator_and_compare_actual_witnesses(study,report):
    assert report["protocol_sha256"] == study.io.digest(report["protocol"])
    goals = [[.425,.190,.058],[.425,.190,.074]]
    assert [t["goal_m"] for t in report["trials"]] == goals
    assert set(map(tuple,goals)).isdisjoint(tuple(t["goal_m"]) for t in report["training"])
    for trial,space in zip(report["trials"],report["goal_spacing"],strict=True):
        forecast = trial["forecast"]
        if not forecast:
            assert trial["ungated_run"] is None and trial["original_label"] == trial["calibrated_label"] == "unscored"
            continue
        assert space["historical_gap_m"] >= .02 and space["train_gap_m"] >= .004 and trial["delta_train_gap_m"] >= .004
        corrected = study.adjusted(forecast,report["model"])
        assert corrected == trial["corrected"]
        assert not corrected["allow"] or forecast["allow"]
        r = trial["ungated_run"]
        assert study.io.digest(r["trace"]) == r["trace_sha256"]
        assert r["peak_requested_nm"] == max(abs(t) for x in r["trace"] if x["command"] for t in x["command"]["requested_nm"])
        assert r["stress_pa"] == max(x["stress_pa"] for x in r["beam"])
        assert trial["calibrated_label"] == study.gate.classify(corrected["allow"],trial["ungated_pass"])
