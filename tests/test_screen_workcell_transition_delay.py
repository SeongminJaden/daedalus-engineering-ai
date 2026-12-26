import json
from pathlib import Path

import pytest

from scripts.screen_workcell_transition_delay import screen

ROOT = Path(__file__).resolve().parents[1]


def test_direction_and_ambiguous_bounds():
    row = dict(node="pin", obstacle="rail", directed_window_s=[1., 0.],
               source_status="bracketed_first_below", candidate_status="bracketed_first_below",
               source_interval_s=[.6, .61], candidate_interval_s=[.5, .51])
    comparison = dict(schema="daedalus.workcell_transition_return.v1", rows=[row])
    result = screen(comparison, .08)["rows"][0]
    assert result["directed_delay_interval_s"] == pytest.approx([.09, .11])
    assert result["status"] == "exceeds_delay_cap"
    assert screen(comparison, .10)["rows"][0]["status"] == "uncertain"
    row["directed_window_s"] = [0., 1.]
    assert screen(comparison, .08)["rows"][0]["status"] == "within_delay_cap"
    row["candidate_status"] = "already_below"
    assert screen(comparison, .08)["rows"][0]["status"] == "unresolved"


def test_archived_controls_and_duplicate_guard():
    controls = json.loads((ROOT/"docs/physical_ai/web-workcell-transition-return-controls-v1.json").read_bytes())
    same = screen(controls["identical"], .005)
    assert any(r["status"] == "within_delay_cap" for r in same["rows"])
    controls["identical"]["rows"].append(controls["identical"]["rows"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        screen(controls["identical"], .005)
