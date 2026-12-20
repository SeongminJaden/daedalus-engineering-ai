import json

import pytest

from scripts.seam_control_gate import ROOT, classify, evaluate, study


def test_views_with_signal_loss_are_unassessed():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-control-gate-v1.json").read_bytes())
    assert report["counts"] == {"accepted": 36, "invalid_depth": 8, "positive_missed": 4}
    for r in report["results"]:
        assert r["detected"] is (False if r["status"] == "accepted" else None)
        if r["status"] == "positive_missed":
            assert r["mode"] == "both_first" and r["translation_m"][0] == 64


def test_thresholds_without_labels():
    zero = dict(view="a", mode="b", valid=True, peak=0.)
    signal = dict(zero, peak=.25)
    assert classify(zero, signal, signal, .25) == ("accepted", True)
    assert classify(signal, signal, zero, .25) == ("zero_alarm", None)
    assert classify(zero, signal, dict(zero, valid=False), .25) == ("invalid_depth", None)
    with pytest.raises(ValueError, match="share"):
        classify(zero, dict(signal, view="other"), zero, .25)
    with pytest.raises(ValueError, match="coverage"):
        classify(zero, signal, dict(zero, peak=float("nan")), .25)


def test_replay_rejects_duplicate_and_ignores_metadata():
    spec = json.loads((ROOT / "workcell-seam-diagnostics-v1.json").read_bytes())
    case = json.loads((ROOT / "workcell-seam-camera-relative-v1.json").read_bytes())["cases"][0]
    original = list(evaluate(case, spec))
    for r in case["results"]:
        del r["expected"], r["detected"]
    case["results"].reverse()
    assert list(evaluate(case, spec)) == original
    case["results"].append(case["results"][0])
    with pytest.raises(ValueError, match="duplicated"):
        list(evaluate(case, spec))
