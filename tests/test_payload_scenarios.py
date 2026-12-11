"""Common catalog choice across independent payload locations."""
import json
import subprocess
import sys

import pytest

from projects.manipulator.payload_scenarios import compare_scenarios
from projects.manipulator.wall_sizing import select_walls

OPTIONS = dict(upper_walls_m=[.003,.004], forearm_walls_m=[.003,.004], limits_nm=[100]*6,
               stress_limit_pa=1.32e6, tool_limit_m=60e-6, target_kg=3., tool_mass_kg=.5, tool_com_m=(.08,.04,0))
CASES = [("centered", [0,0,0]), ("forward", [.04,0,.02])]


def test_common_design_matches_intersection_and_reports_named_failure():
    result = compare_scenarios(CASES, **OPTIONS)
    common = None
    for _, center in CASES:
        direct = select_walls(**OPTIONS, payload_com_m=center)
        eligible = {(r["upper_wall_m"],r["forearm_wall_m"]) for r in direct["candidates"] if r["passes"]}
        common = eligible if common is None else common & eligible
    assert common == {(.004,.003),(.004,.004)}
    assert common == {(r["upper_wall_m"],r["forearm_wall_m"]) for r in result["candidates"] if not r["failed_scenarios"]}
    assert result["selected"]["arm_link_mass_kg"] == pytest.approx(1.950296982)
    assert result["selected"]["worst_displacement_m"] == pytest.approx(54.22822475e-6)
    assert result["selected"]["displacement_witness"]["scenario"] == "forward"
    restricted = compare_scenarios(CASES, **(OPTIONS | dict(upper_walls_m=[.003],forearm_walls_m=[.003])))
    assert restricted["common_count"] == 0 and restricted["selected"] is None
    failures = restricted["candidates"][0]["failed_scenarios"]
    assert failures.keys() == {"forward"}
    assert {f["check"] for f in failures["forward"]} == {"stress","displacement"}


def test_cli_minimax_includes_reserve_and_actual_geometry():
    args = [sys.executable,"-m","projects.manipulator.payload_scenarios","--upper-walls-m",".004",
            "--forearm-walls-m",".003",".004","--limits-nm",*(["100"]*6),"--stress-limit-pa","1e8",
            "--tool-limit-m",".1","--required-reserve-kg",".2","--wall-undersize-m",".0001",".0001",
            "--selection-objective","min-worst-displacement","--scenario","a","0","0","0",
            "--scenario","b",".04","0",".02"]
    result = json.loads(subprocess.check_output(args))
    selected = result["selected"]
    assert selected["forearm_wall_m"] == .004
    assert selected["displacement_witness"] == dict(scenario="b",payload_com_m=[.04,0,.02],load_case="reserve",
            payload_kg=3.2,endpoint="both_reduced",pose="extended")


@pytest.mark.parametrize("cases", [[],[("a",[0,0,0])]*9,
                                  [("a",[0,0,0]),("a",[0,0,0])], [("a",[0,0])], [("a",[0,0,float("inf")])]])
def test_invalid_scenarios(cases):
    with pytest.raises(ValueError):
        compare_scenarios(cases, **OPTIONS)
