import json

import pytest

from scripts import workcell_instance_labels as labels


def test_replay():
    data = labels.study()
    assert data == json.loads((labels.ROOT/"workcell-instance-labels-v1.json").read_text())
    flat,shared = data["cases"]["flat"],data["cases"]["shared"]
    assert flat["rays"] == shared["rays"] == 1080
    assert flat["node"] == flat["mesh"] == shared["node"]
    assert shared["node"]["best_correct_sites"] == 120
    groups = shared["mesh"]["groups"]
    assert sorted(len(g["sites"]) for g in groups)==[4,4,4,24,36,48]
    assert len(set(n for g in groups for n in g["sites"])) == 120


def test_equal_site_weighting():
    points = [("left",0,0),("right",.006,.008),("other",1,1)]
    result = labels.score(points,["a","a","b"])
    assert result["ambiguous_sites"] == 2 and result["best_correct_sites"] == 2
    assert result["max_mm"] == pytest.approx(5)
    assert result["rms_mm"] == pytest.approx((50/3)**.5)
    with pytest.raises(ValueError):
        labels.score(points,["a","b"])
