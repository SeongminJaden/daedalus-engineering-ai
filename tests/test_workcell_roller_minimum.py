from hashlib import sha256
import json

import pytest

from scripts import workcell_roller_minimum as study


def test_common_minimum_and_separate_control():
    root = study.prior.phase.prior.fit.prior.ROOT
    raw = (root / "workcell-roller-columns-v1.json").read_bytes()
    doc = json.loads((root / "workcell-roller-minimum-v1.json").read_text())
    assert sha256(raw).hexdigest() == study.PARENT == doc["parent_sha256"]
    trials = doc["trials"]
    assert len(trials) == 8
    assert [t["x_mm"] for t in trials] == list(study.candidates(json.loads(raw)["cases"]))
    assert trials[0]["x_mm"] == [-8,1,4,8]
    assert study.minimum(trials) == doc["minimum_sets_mm"] == [[-8,k,1,4,8] for k in (-4,-1,0)]
    for t in trials:
        for row in t["fits"]:
            assert row["suffix_only"] == (row["roller"] == 12)
            if row["decision"] == "pass":
                assert row["upper_mm"] <= .1
            else:
                assert row["lower_mm"] > .1
    assert [t["x_mm"] for t in trials if all(r["decision"] == "fail" for r in t["fits"])] == [
        [-8,-4,0,1,4,8], [-8,-4,-1,0,1,4,8]]


def test_unresolved_smaller_set_blocks_minimality():
    def trial(size, decision):
        return dict(x_mm=list(range(size)), fits=[dict(decision=decision, suffix_only=False)])
    with pytest.raises(ValueError, match="unresolved"):
        study.minimum([trial(4, "unresolved"), trial(5, "fail")])
