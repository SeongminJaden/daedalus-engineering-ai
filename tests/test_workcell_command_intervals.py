from itertools import combinations
import json

import pytest

from scripts.workcell_command_intervals import ROOT, STEP_UM, cover, study


def test_minimum_cover_against_exhaustive_small_sets():
    grid = range(5)
    candidates = [(a,b) for a in grid for b in grid if a <= b]
    for intervals in combinations(candidates, 3):
        selected = cover(dict(enumerate(intervals)))
        optimal = next(n for n in range(1,4) if any(
            all(any(lo <= v <= hi for v in values) for lo,hi in intervals)
            for values in combinations(grid,n)))
        assert len(selected) == optimal
    with pytest.raises(ValueError):
        cover({"empty": (4,3)})


def test_archived_axes_have_disjoint_witnesses_and_full_coverage():
    result = study()
    assert result == json.loads((ROOT / "workcell-command-intervals-400.json").read_bytes())
    rows = {r["name"]: r for r in result["rows"]}
    assert len(rows) == 36 and len(result["commands"]) == 11
    previous = -1
    commands = set()
    for cmd in result["commands"]:
        witness = rows[cmd["witness"]]
        assert previous < witness["lower_step"] <= witness["upper_step"] == cmd["step"]
        previous = cmd["step"]
        commands.add(previous * STEP_UM)
    for row in rows.values():
        assert row["assigned"]["command_um"] in commands
        assert row["previous"]["contact_mm"] is not None
        for key in ("first", "assigned"):
            assert row[key]["contact_mm"] is None and row[key]["slack_um"] > 0
            assert row["lower_step"]*STEP_UM <= row[key]["command_um"] <= row["upper_step"]*STEP_UM
