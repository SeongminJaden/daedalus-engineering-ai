from itertools import combinations, combinations_with_replacement
import json

import pytest

from scripts.workcell_command_travel import ROOT, minimum_travel, study


def test_minimum_against_all_small_command_sets():
    grid = range(4)
    intervals = tuple(combinations_with_replacement(grid, 2))
    for cases in combinations_with_replacement(intervals, 4):
        best = min((count, sum(min(v for v in cmds if lo <= v <= hi) for lo, hi in cases))
                   for count in range(1, 5) for cmds in combinations(grid, count)
                   if all(any(lo <= v <= hi for v in cmds) for lo, hi in cases))
        cost, selected = minimum_travel(dict(enumerate(cases)))
        assert (len(set(selected)), cost) == best


def test_job_400_travel_and_clearance_tradeoff():
    d = study()
    assert d == json.loads((ROOT / "workcell-command-travel-400.json").read_bytes())
    assert len(d["rows"]) == 36 and len(d["command_steps"]) == 11
    assert d["previous_total_um"] - d["total_um"] == pytest.approx(249.96)
    assert 0 < d["min_slack_um"] < d["previous_min_slack_um"]
    assert all(r["contact_mm"] is None for r in d["rows"])
