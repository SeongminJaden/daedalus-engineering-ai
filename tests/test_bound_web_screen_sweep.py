import json
from pathlib import Path

import pytest

from scripts.bound_web_screen_sweep import bound, interval_bound, sample_times
from scripts.prepare_web_occlusion_workcell import prepare


def test_bound_does_not_mistake_clear_endpoints_for_clear_sweep():
    assert interval_bound(2, 2, 10) == 0
    assert interval_bound(5, 5, 2) == pytest.approx(4, abs=2e-6)
    assert interval_bound(5, 7, 2) == pytest.approx(5, abs=2e-6)
    with pytest.raises(ValueError):
        interval_bound(1, 5, 1)


def test_source_and_omission_are_distinguished():
    source, omitted = prepare()
    result = bound(source)
    archived = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/web-screen-sweep-bound-v1.json").read_text())
    assert result == archived
    assert result["status"] == "bounded"
    assert len(result["intervals"]) == 8
    assert 0 <= result["minimum_lower_bound_mm"] <= min(
        min(r["start_gap_mm"],r["end_gap_mm"]) for r in result["intervals"])
    refined = bound(source, subdivisions=2)
    assert len(refined["intervals"]) == 16
    assert refined["minimum_lower_bound_mm"] >= result["minimum_lower_bound_mm"] - 1e-6
    assert bound(omitted)["status"] == "unresolved"


def test_subdivision_preserves_all_keys_and_respects_budget():
    import numpy as np
    motion = {"pin":("linear",np.array([0.,.25,1.]),np.zeros((3,3)))}
    times = sample_times(motion, 4)
    assert len(times) == 9 and .25 in times and times[0] == 0 and times[-1] == 1
    crowded = {"pin":("linear",np.linspace(0,1,10),np.zeros((10,3)))}
    assert sample_times(crowded, 2) is None
    with pytest.raises(ValueError,match="subdivisions"):
        sample_times(motion,3)
