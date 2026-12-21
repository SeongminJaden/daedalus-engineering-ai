import json

import numpy as np

from scripts import workcell_pin_protocol as model


def test_no_mixing_estimators_or_lowering_quorum():
    mean = np.array([1., 2., 0.])
    median = np.array([2., -1., 0.])
    both = np.array([True, True, False])
    assert model.decide(mean, median, both, True) == "abstain"
    assert model.decide(mean, np.zeros(3), both, True) == "accept_median"
    assert model.decide(mean, median, ~both, True) == "abstain"
    assert model.decide(mean, median, np.ones(3, bool), False) == "reject_corner"


def test_every_fault_and_clean_control():
    doc = json.loads((model.refs.ROOT / "workcell-pin-protocol-v1.json").read_text())
    assert doc == model.study()
    clean, *faults = doc["cases"]
    assert clean["counts"] == {"accept_mean": 248, "accept_median": 200}
    assert len(faults) == 20
    assert sum(bool(r["failed_layouts"]) for r in faults) == 18
    for row in faults:
        assert row["counts"] in ({"abstain": 448}, {"reject_corner": 448})
