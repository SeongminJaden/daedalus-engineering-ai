from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_pairs as model


def test_strict_persistence_and_direction():
    assert model.classify([.1,.2,.3,.4,.5]) == "nonpersistent"
    assert model.classify([.2]*5) == "early"
    assert model.classify([-.2]*5) == "late"
    assert model.classify([-.2]*4+[.2]) == "reversal"
    with pytest.raises(ValueError):
        model.classify([np.nan]*5)


def test_paired_end_asymmetry_and_best_height():
    raw = (model.ROOT / "workcell-roller-axial-v1.json").read_bytes()
    doc = model.study()
    assert doc == json.loads((model.ROOT / "workcell-roller-pairs-v1.json").read_text())
    assert sha256(raw).hexdigest() == model.PARENT == doc["parent_sha256"]
    assert len(doc["pairs"]) == 184
    hits = []
    for pair in doc["pairs"]:
        for sign,key in [(-1,"negative"),(1,"positive")]:
            if pair[key] != "nonpersistent":
                assert sign*pair["center_mm"] > 0
                hits.append(pair[key])
    assert hits.count("early") == 9 and hits.count("late") == 32
    assert [r["roller"] for r in doc["controls"] if r["residual_mm"] > .1] == [17]
    for c in doc["controls"]:
        errors = np.array([r["shifts_mm"][1] for r in json.loads(raw)["cases"]
                           if r["roller"] == c["roller"]]) - c["subtract_mm"]
        assert errors.max() == pytest.approx(c["residual_mm"])
        assert errors.min() == pytest.approx(-c["residual_mm"])
