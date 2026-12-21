from itertools import combinations, combinations_with_replacement
import json

import pytest

from scripts.workcell_command_slack import optimize, study, travel


def test_exact_slack_and_travel_against_small_discrete_instances():
    grid = range(4)
    def slack(site, step):
        return (site+1)*step + site
    for cases in combinations_with_replacement(list(combinations_with_replacement(grid, 2)), 3):
        intervals = dict(enumerate(cases))
        optimum, allowed, _ = optimize(intervals, slack)
        cost, commands = travel.minimum_travel(allowed)
        feasible = []
        for chosen in combinations(grid, len(commands)):
            values = [[v for v in chosen if lo <= v <= hi] for lo,hi in cases]
            if all(values):
                threshold = min(slack(i, max(v)) for i,v in enumerate(values))
                distance = sum(min(v for v in vals if slack(i,v) >= threshold)
                               for i,vals in enumerate(values))
                feasible.append((-threshold, distance))
        assert (-optimum, cost) == min(feasible)


def test_strict_improvement_requires_twelve_magnitudes():
    result = study()
    assert result == json.loads((travel.ROOT / "workcell-command-slack-400.json").read_bytes())
    rows = {r["name"]:r for r in result["rows"]}
    assert len(rows) == 36 and len(result["command_steps"]) == 11
    assert len(result["strict_disjoint_sites"]) == 12
    previous = -1
    for site in result["strict_disjoint_sites"]:
        row = rows[site]
        assert previous < row["strict_lower_step"] <= row["upper_step"]
        previous = row["upper_step"]
    assert all(r["contact_mm"] is None for r in rows.values())
    assert min(r["slack_um"] for r in rows.values()) == result["min_slack_um"]
    assert sum(r["command_um"] for r in rows.values()) == pytest.approx(4015.96)
