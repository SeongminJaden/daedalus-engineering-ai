import json

import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_witnesses import ANGLES, cover, study


def test_cover_avoids_first_largest_tie():
    cases = [dict(omissions_deg=a) for a in ([0, 45], [0, 90], [45, 135])]
    assert cover(cases) == cases[1:]
    with pytest.raises(ValueError):
        cover(cases[:2])


def test_minimal_fixture_and_counterexamples():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-jaw-witnesses.json").read_bytes())
    assert data["full_coverage_origins"] == 25
    assert [r["name"] for r in data["minimum"]] == ["bushing-2-0", "bushing-2-2"]
    assert min(len(r["names"]) for r in data["common_origin_trials"]) == 2
    seen = set()
    for case in data["minimum"]:
        assert case["origin_um"] == [0, 0] and case["four_peak_um"] > 100
        for w in case["witnesses"]:
            assert w["worst_travel_um"] <= 80
            failed = [a for a, e in zip(ANGLES, w["peak_by_axis_um"], strict=True) if e > 100]
            assert failed == [w["omitted_deg"]]
            seen.update(failed)
    assert seen == set(ANGLES)
