import json

import pytest

from scripts.compare_app_landmark_registration import compare


def fixture():
    pts = [[0,0,0], [1,0,0], [0,1,0], [0,0,1], [.2,.3,.4]]
    return dict(schema="daedalus.metric_landmarks.v1", units="m",
                provenance=dict(source_id="synthetic-test", permitted_use="local evaluation"),
                landmarks=[dict(id=str(i), split="heldout" if i == 4 else "anchor",
                                reference=p, observed=[1.1*x+.01 for x in p]) for i,p in enumerate(pts)])


def test_heldout_registration_and_scale():
    doc = fixture()
    result = compare(json.dumps(doc).encode())
    assert result["heldout_count"] == 1
    assert result["results"]["similarity"]["scale"] == pytest.approx(1/1.1)
    assert result["results"]["similarity"]["heldout_max_mm"] < 1e-8
    assert result["results"]["rigid"]["heldout_max_mm"] > 1
    doc["landmarks"][-1]["observed"][0] += .1
    assert compare(json.dumps(doc).encode())["results"]["similarity"]["heldout_max_mm"] > 90


def test_reject_duplicate_and_missing_holdout():
    doc = fixture()
    doc["landmarks"][-1]["id"] = "0"
    with pytest.raises(ValueError):
        compare(json.dumps(doc).encode())
    doc = fixture()
    doc["landmarks"][-1]["split"] = "anchor"
    with pytest.raises(ValueError):
        compare(json.dumps(doc).encode())
