import json

import numpy as np
import pytest

from scripts import workcell_roller_uncertainty as model


def test_interval_decisions_include_interior_bias_and_boundary():
    errors = np.array([[0., 0.], [.15, .15], [-.15, .15], [.31, .31]])
    assert model.classify(errors, .2).tolist() == ["abstain", "abstain", "flag", "flag"]
    assert model.classify(errors[:1], .1, guard=0).item() == "pass"
    assert model.classify(errors[:1], .1).item() == "abstain"
    with pytest.raises(ValueError):
        model.classify(errors, -.1)


def test_replay_and_monotone_coverage():
    doc = json.loads((model.ROOT / "workcell-roller-uncertainty-v1.json").read_text())
    assert model.study() == doc
    assert len(doc["cases"]) == 20
    for mode in ("one_biased", "both_bounded", "pin0_only", "pin1_only"):
        rows = [r for r in doc["cases"] if r["mode"] == mode]
        expected = [0, 0, 0, 1, 2] if mode == "one_biased" else [0, 0, 1, 2, 54]
        assert [r["abstained"] for r in rows] == expected
        for r in rows:
            assert r["passed"] + r["flagged"] + r["abstained"] == 96
            assert sum(len(s["rollers"]) for s in r["uncertain"]) == r["abstained"]
