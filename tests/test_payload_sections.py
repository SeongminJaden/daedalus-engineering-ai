"""Static effects of changing hollow link sections on a six-axis arm."""
import json
from math import inf, nan, pi
import subprocess
import sys

import pytest

from core.assembly import STANDARD_GRAVITY
from projects.manipulator.arm import Section, starting_sections
from projects.manipulator.payload import screen
from projects.manipulator.spec import SPEC


LIMITS = [10, 30, 18, 5, 8, 5]
TOOL = dict(tool_mass_kg=.5, tool_com_m=(.08, .04, 0.))
THIN = Section(.07, .05, .002)


def test_forearm_moment_changes_match_horizontal_beam():
    result = screen(LIMITS, **TOOL, section_overrides={"forearm": THIN},
                    waypoints={"pick": [0., -.8, 0., 0., 0., 0.],
                               "place": [0., .8, 0., 0., 0., 0.]}, interior_samples=1)
    # Only the cavity changes, from 62 by 42 mm to 66 by 46 mm.
    dm = (.062 * .042 - .066 * .046) * SPEC.forearm_m * 2670.
    elbow_arm = SPEC.forearm_m / 2
    assert result["delta_link_mass_kg"] == pytest.approx(dm)
    assert result["sample_count"] == 3
    for design in (result["baseline"], result["candidate"]):
        assert design["limiting_pose"] == "segment-1@1/2"
        assert design["limiting_joint"] == "j3_elbow"
    moments = result["delta_required_nm"]
    assert moments["j2_shoulder"] == pytest.approx(
        1.3 * STANDARD_GRAVITY * dm * (SPEC.upper_arm_m + elbow_arm))
    assert moments["j3_elbow"] == pytest.approx(1.3 * STANDARD_GRAVITY * dm * elbow_arm)
    assert moments["j5_wrist_pitch"] == 0.
    assert result["delta_max_payload_kg"] == pytest.approx(
        -dm * elbow_arm / (SPEC.reach_m - SPEC.upper_arm_m))


def test_identical_sections_preserve_tool_path_and_limits():
    result = screen(LIMITS, **TOOL, section_overrides=starting_sections())
    assert result["baseline"] == result["candidate"]
    assert result["baseline"]["max_payload_kg"] == screen(LIMITS, **TOOL)["max_payload_kg"]
    assert result["delta_link_mass_kg"] == result["delta_max_payload_kg"] == 0.
    assert not any(result["delta_required_nm"].values())


def test_unbounded_and_infeasible_cases_have_no_numeric_payload_delta():
    vertical = {"up": [0., pi / 2, 0., 0., 0., 0.]}
    for limits, poses, feasible in [(LIMITS, vertical, True), ([.01] * 6, None, False)]:
        result = screen(limits, waypoints=poses, section_overrides={"forearm": THIN})
        assert result["baseline"]["feasible"] is feasible
        assert result["delta_max_payload_kg"] is None


@pytest.mark.parametrize("overrides", [
    {}, {"unknown": THIN}, {"forearm": [.07, .05, .002]},
    {"forearm": Section(.07, .05, .025)}, {"forearm": Section(.07, .05, 0.)},
    {"forearm": Section(-.07, .05, .002)}, {"forearm": Section(nan, .05, .002)},
    {"forearm": Section(.07, inf, .002)}, {"forearm": Section(True, .05, .002)},
])
def test_invalid_section(overrides):
    with pytest.raises(ValueError):
        screen(LIMITS, section_overrides=overrides)


def test_cli_combines_overrides_and_rejects_duplicates():
    command = [sys.executable, "-m", "projects.manipulator.payload",
               "--limits-nm", *map(str, LIMITS), "--tool-mass-kg", ".5",
               "--tool-com-m", ".08", ".04", "0", "--compare-section", "forearm",
               ".07", ".05", ".002", "--compare-section"]
    report = json.loads(subprocess.check_output(
        command + ["upper_arm", ".08", ".06", ".002"], timeout=15))
    assert report["candidate"]["link_mass_kg"] == pytest.approx(1.589213575)
    assert report["candidate"]["max_payload_kg"] == pytest.approx(2.538761792)
    assert report["sections"]["forearm"]["baseline"]["wall_thickness_m"] == .004
    duplicate = subprocess.run(command + ["forearm", ".08", ".06", ".002"],
                               capture_output=True, text=True, timeout=15)
    assert duplicate.returncode == 2
    assert "Duplicate section" in duplicate.stderr
