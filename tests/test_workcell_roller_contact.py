from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_roller_contact as model


def test_maximum_of_each_surface_not_maximum_of_differences():
    source = np.array([1., 0.])
    result = model.contact(source, source[::-1])
    assert result["first_touch"] == "within"
    assert result["outside_points"] == 2
    assert model.contact(source, source+.2)["first_touch"] == "early"
    assert model.contact(source, source-.2)["first_touch"] == "late"
    with pytest.raises(ValueError):
        model.contact(source, np.array([np.nan, 1.]))


def test_exact_owners_and_distinct_decisions():
    doc = json.loads((model.ROOT / "workcell-roller-contact-v1.json").read_text())
    for name, digest in model.PARENTS.items():
        assert sha256((model.ROOT / name).read_bytes()).hexdigest() == doc["parents"][name] == digest
    assert doc["excluded"] == [dict(roller=12, owners=["roller-12_1"])]
    rows = doc["cases"]
    assert [r["roller"] for r in rows] == sorted(set(range(24)) - {12})
    assert all(r["first_touch"] == "within" and abs(r["first_touch_shift_mm"]) <= .1 for r in rows)
    assert sum(r["refit"] == "fail" for r in rows) == 17
    d = np.array([r["point_shifts_mm"] for r in rows])
    assert d.shape == (23,21)
    assert (d > .1).sum() == 114 and (d < -.1).sum() == 57
    assert (abs(d) > .1).sum(axis=1).tolist() == [r["outside_points"] for r in rows]
