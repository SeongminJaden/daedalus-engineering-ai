import json

import numpy as np
import pytest

from scripts.workcell_four_marks import NOMINAL, isolate, study
from scripts.workcell_ring_center import ROOT


def test_similarity_with_one_unknown_bad_mark():
    angle = np.exp(.27j)
    centre = 4000+12000j
    points = 1.002*(centre+angle*NOMINAL)
    mask, centres, turns = isolate(points+np.eye(4)*(40+70j))
    np.testing.assert_array_equal(mask,np.eye(4,dtype=bool))
    np.testing.assert_allclose(centres[mask],centre)
    np.testing.assert_allclose(turns[mask],angle)
    assert isolate(points[None])[0].all()
    assert not isolate(np.zeros((1,4)))[0].any()
    with pytest.raises(ValueError):
        isolate(np.full((1,4),np.nan))


def test_archive_abstains_and_recovers():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-four-marks-400.json").read_bytes())
    for r in doc["cases"]:
        assert r["unique"]+r["ambiguous"]+r["no_fit"] == doc["phase_count"]
        if r["case"]=="symmetric":
            assert r["no_fit"] == 256 and r["worst_gap_um"] is None
        elif r["case"]=="scale_only":
            assert r["ambiguous"] == 256 and r["worst_gap_um"] is None
        else:
            assert r["omitted_counts"][int(r["case"].startswith("right"))] == r["unique"] > 0
            assert r["contacts"] == 0 and r["worst_gap_um"] > 9
