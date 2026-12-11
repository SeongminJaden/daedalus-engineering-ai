"""Catalog tube sizing against structural and actuator limits."""
import json
import subprocess
import sys

import pytest

from projects.manipulator.wall_sizing import select_walls


KW = dict(stress_limit_pa=1.32e6, tool_limit_m=60e-6, limits_nm=[10,32,21,5,8,5],
          target_kg=3., tool_mass_kg=.5, tool_com_m=(.08,.04,0.))


def test_lightest_pair_on_unsorted_catalog_and_independent_mass_difference():
    report = select_walls([.004, .002, .003], [.003, .002, .004, .003], **KW)
    chosen = report["selected"]
    assert len(report["candidates"]) == 9
    assert chosen["upper_wall_m"] == chosen["forearm_wall_m"] == .003
    assert chosen["peak_tool_bending_m"] == pytest.approx(58.813e-6, rel=2e-5)
    assert chosen["peak_root_stress_pa"] == pytest.approx(1.312e6, rel=1e-4)
    pairs = {(r["upper_wall_m"], r["forearm_wall_m"]): r for r in report["candidates"]}
    thin_forearm = pairs[.004, .002]
    assert thin_forearm["bending_passes"] and not thin_forearm["stress_passes"]
    assert thin_forearm["stress_link"] == "forearm"
    # Increasing forearm wall alone adds the aluminum volume of the lost cavity.
    from projects.manipulator.spec import SPEC
    dm = ((.07 - .006)*(.05 - .006) - (.07 - .008)*(.05 - .008))*SPEC.forearm_m*2670.
    assert pairs[.003, .004]["arm_link_mass_kg"] - chosen["arm_link_mass_kg"] == pytest.approx(dm)
    assert chosen["arm_link_mass_kg"] == min(r["arm_link_mass_kg"] for r in pairs.values() if r["passes"])


def test_torque_and_displacement_can_each_exclude_a_structurally_valid_candidate():
    for override, failed in (({"limits_nm": [.1]*6}, "torque_passes"),
                             ({"tool_limit_m": 1e-6}, "bending_passes")):
        report = select_walls([.004], [.004], **(KW | override))
        assert report["selected"] is None and report["candidates"][0]["stress_passes"]
        assert not report["candidates"][0][failed]


@pytest.mark.parametrize("gauges", [[], [0.], [.0001]*9, [float("nan")], [.05]])
def test_invalid_gauge(gauges):
    with pytest.raises(ValueError, match="gauge"):
        select_walls([.004], gauges, **KW)


def test_wall_catalog_cli_runs():
    result = subprocess.check_output([sys.executable, "-m", "projects.manipulator.wall_sizing",
                                      "--upper-walls-m", ".004", "--forearm-walls-m", ".004",
                                      "--stress-limit-pa", "1e7", "--tool-limit-m", ".001",
                                      "--limits-nm", "10", "32", "21", "5", "8", "5"])
    assert json.loads(result)["selected"]["passes"]


def test_wall_undersize_replays_each_discrete_geometry_and_changes_selection():
    r = select_walls([.003, .004], [.003], wall_undersize_m=(.0002, .0002), **KW)
    rejected, chosen = r["candidates"]
    assert rejected["endpoints"]["nominal"]["passes"] and not rejected["passes"]
    assert not rejected["stress_passes"] and not rejected["bending_passes"]
    assert set(rejected["failed_endpoints"]) == {"upper_reduced", "forearm_reduced", "both_reduced"}
    assert r["selected"] == chosen and chosen["upper_wall_m"] == .004
    for name, point in rejected["endpoints"].items():
        exact = select_walls([point["upper_wall_m"]], [point["forearm_wall_m"]], **KW)
        assert point == exact["candidates"][0]
        if name != "nominal":
            assert point["arm_link_mass_kg"] < rejected["arm_link_mass_kg"]
    # The upper-only reduction has higher stress than simultaneous thinning.
    assert rejected["endpoints"]["upper_reduced"]["peak_root_stress_pa"] > (
        rejected["endpoints"]["both_reduced"]["peak_root_stress_pa"])


def test_only_forearm_tolerance_has_two_unique_endpoints():
    row = select_walls([.004], [.003], wall_undersize_m=(0., .0002), **KW)["selected"]
    assert set(row["endpoints"]) == {"nominal", "forearm_reduced"}


@pytest.mark.parametrize("loss", [(-.001, 0.), (.004, 0.), (0., float("nan")), (0.,)])
def test_invalid_wall_undersize(loss):
    with pytest.raises(ValueError, match="undersize"):
        select_walls([.004], [.003], wall_undersize_m=loss, **KW)
