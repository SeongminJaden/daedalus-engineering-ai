import json

import pytest

from scripts.workcell_jacket_tolerance import DATA, evaluate


def test_opposing_edges_and_transfer():
    bounds = [(-2,1.3),(-1.4,2)]
    best = evaluate(bounds,.002,.006)
    assert best["shift_mm"] == pytest.approx(-.05)
    assert best["corner_min_mm"] == pytest.approx(.065)
    assert evaluate(bounds,.002,.006,command=0)["side_margin_mm"] == pytest.approx(.015)


@pytest.mark.parametrize("center,width", [(-.001,0),(0,-.01),(0,2.54),(float("nan"),0)])
def test_bad_errors(center,width):
    with pytest.raises(ValueError):
        evaluate([(-2,2)]*2,center,width)


def test_archived_tolerance_boundary():
    study = json.loads((DATA/"workcell-jacket-tolerance-v1.json").read_bytes())
    bounds = study["export"]["bounds_mm"]
    for row in study["export"]["rows"]:
        assert evaluate(bounds,row["center_error_mm"],row["full_width_error_mm"]) == pytest.approx(row)
    assert evaluate(bounds,.002,.004)["side_margin_mm"] == pytest.approx(.00081292725)
    assert evaluate(bounds,.002,.006)["side_margin_mm"] == pytest.approx(-.00018707275)
    assert study["source_to_export"]["corner_min_mm"] < 0 < study["export_to_source"]["corner_min_mm"]
