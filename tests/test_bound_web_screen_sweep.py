import json
from pathlib import Path

import pytest

from scripts.bound_web_screen_sweep import bound, interval_bound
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
    assert bound(omitted)["status"] == "unresolved"
