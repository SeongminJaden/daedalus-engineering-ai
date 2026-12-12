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


def test_beam_response_matches_cantilever_load_and_couple_superposition():
    import numpy as np
    from projects.manipulator.arm import build_arm
    from projects.manipulator.payload_bending import _cantilever

    link = build_arm().link("forearm")
    b, h, t = .050, .070, .004
    length, modulus = link.length_m, 69.e9
    area = b * h - (b - 2*t) * (h - 2*t)
    iz = (b * h**3 - (b - 2*t) * (h - 2*t)**3) / 12
    iy = (h * b**3 - (h - 2*t) * (b - 2*t)**3) / 12
    # Force (3, -4, 6), end couple (7, -2, 5) and total uniform load
    # (1, -8, 2). Torsion about X does not contribute normal stress.
    stress, displacement, rotation = _cantilever(link, np.array([3., -4., 6.]),
                                     np.array([7., -2., 5.]), np.array([1., -8., 2.]), modulus)
    mz_root = 5 - 4*length - 8*length/2
    my_root = -2 - 6*length - 2*length/2
    expected_stress = 4/area + abs(mz_root)*h/(2*iz) + abs(my_root)*b/(2*iy)
    dy = (-4*length**3/3 + 5*length**2/2 - 8*length**3/8) / (modulus*iz)
    dz = (6*length**3/3 + 2*length**2/2 + 2*length**3/8) / (modulus*iy)
    assert stress == pytest.approx(expected_stress)
    assert displacement == pytest.approx([0., dy, dz])
    rz = (-4*length**2/2 + 5*length - 8*length**2/6) / (modulus*iz)
    ry = -(6*length**2/2 + 2*length + 2*length**2/6) / (modulus*iy)
    assert rotation == pytest.approx([0., ry, rz])


def test_forearm_horizontal_root_stress_cross_checks_elbow_torque():
    result = screen(LIMITS, **TOOL, section_overrides={"forearm": THIN})
    for design, wall in (("baseline", .004), ("candidate", .002)):
        row = result[design]
        beam = row["beam_peaks"]["forearm"]
        elbow = next(item for item in row["joint_requirements"] if item["joint"] == "j3_elbow")
        assert beam["root_normal_stress_pa_pose"] == elbow["limiting_pose"] == "extended"
        section_modulus = (.05 * .07**3 - (.05 - 2*wall) * (.07 - 2*wall)**3) / (6 * .07)
        assert beam["root_normal_stress_pa"] == pytest.approx(
            elbow["required_nm"] / (1.3 * section_modulus))
    after = result["candidate"]["beam_peaks"]["forearm"]
    before = result["baseline"]["beam_peaks"]["forearm"]
    assert 1.80 < after["tip_transverse_deflection_m"] / before["tip_transverse_deflection_m"] < 1.82


def test_fixed_tool_centroid_shifts_bending_response_at_equal_mass():
    def peaks(offset_x):
        return screen(LIMITS, tool_mass_kg=.5, tool_com_m=(offset_x, 0., 0.),
                      waypoints={"reach": [0.] * 6}, section_overrides={"forearm": THIN}
                      )["candidate"]["beam_peaks"]["forearm"]

    centred, remote = peaks(0.), peaks(.08)
    # Moving the same mass along +X adds only an end couple of m g dx.
    from core.materials import get_material
    modulus = get_material(SPEC.materials["link"]).axial_modulus_pa()
    iz = (.05 * .07**3 - .046 * .066**3) / 12
    expected = .5 * STANDARD_GRAVITY * .08 * SPEC.forearm_m**2 / (2 * modulus * iz)
    assert remote["tip_transverse_deflection_m"] - centred["tip_transverse_deflection_m"] == pytest.approx(expected)


def test_incremental_tool_displacement_matches_one_uniform_beam_with_rigid_extension():
    from core.materials import get_material

    # Identical tubes in a straight line can be integrated as a single beam.
    # A 1 kg incremental payload removes the unchanged gravity bias.
    length = SPEC.upper_arm_m + SPEC.forearm_m
    reach = SPEC.reach_check_m()
    offset = reach - length
    iz = (.05 * .07**3 - .046 * .066**3) / 12
    modulus = get_material(SPEC.materials["link"]).axial_modulus_pa()
    expected = STANDARD_GRAVITY * (reach**3 - offset**3) / (3 * modulus * iz)
    samples = []
    for target in (0., 1.):
        result = screen(LIMITS, target_kg=target, waypoints={"reach": [0.] * 6},
                        section_overrides={"upper_arm": THIN, "forearm": THIN})
        samples.append(result["candidate"]["tool_bending"]["poses"]["reach"]["total_world_m"])
    delta = [a - b for a, b in zip(samples[1], samples[0])]
    assert delta == pytest.approx([0., -expected, 0.], rel=1e-9, abs=1e-14)


def test_bent_tool_displacements_rotate_with_base_yaw():
    import numpy as np

    poses = {"front": [0., .5, -1., 0., .5, 0.], "side": [pi/2, .5, -1., 0., .5, 0.]}
    result = screen(LIMITS, **TOOL, waypoints=poses, section_overrides={"forearm": THIN})
    rows = result["candidate"]["tool_bending"]["poses"]
    assert abs(rows["front"]["total_world_m"][0]) > 1e-6
    for key in ("direct_world_m", "from_rotation_world_m", "total_world_m"):
        x, y, z = rows["front"][key]
        assert rows["side"][key] == pytest.approx([z, y, -x], abs=1e-13)
    for row in rows.values():
        combined = np.array(row["direct_world_m"]) + row["from_rotation_world_m"]
        assert row["total_world_m"] == pytest.approx(combined)
        assert row["magnitude_m"] == pytest.approx(np.linalg.norm(combined))


def test_joint_spring_increment_matches_static_virtual_work():
    # Incrementing just the tip mass by 1 kg on the extended arm. Only J2,
    # J3 and J5 pitch about Z with nonzero horizontal tool levers.
    stiffness = [20000, 40000, 30000, 15000, 15000, 10000]
    reach = SPEC.reach_check_m()
    levers = [reach, reach - SPEC.upper_arm_m, reach - SPEC.upper_arm_m
              - SPEC.forearm_m - SPEC.wrist_spacing_m]
    expected = STANDARD_GRAVITY * sum(r**2 / k for r, k in zip(levers, stiffness[1:3] + stiffness[4:5]))
    rows = [screen(LIMITS, target_kg=m, **TOOL, joint_stiffness_nm_rad=stiffness,
                   waypoints={"reach": [0.] * 6})["tool_with_joint_compliance"]["poses"]["reach"]
            for m in (0., 1.)]
    delta = [a - b for a, b in zip(rows[1]["joints_world_m"], rows[0]["joints_world_m"])]
    assert delta == pytest.approx([0., -expected, 0.], abs=1e-13)


def test_joint_displacement_matches_forward_pose_difference_and_scaling():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.arm import build_arm

    arm = build_arm()
    q = [.4, -.3, .6, .5, -.4, .2]
    stiffness = [20000, 40000, 30000, 15000, 15000, 10000]
    def model(scale, margin):
        return screen(LIMITS, **TOOL, margin=margin, waypoints={"spatial": q},
                      joint_stiffness_nm_rad=[scale * k for k in stiffness],
                      section_overrides={"forearm": THIN})["candidate"]
    soft, stiff = model(1, 1), model(2, 1.8)
    row = soft["tool_with_joint_compliance"]["poses"]["spatial"]
    twist = np.array(row["twist_rad"])
    # Independent position derivative along the solved elastic twist.
    tool_plus = forward_kinematics(arm, q + twist / 2).tool_position()
    tool_minus = forward_kinematics(arm, q - twist / 2).tool_position()
    assert tool_plus - tool_minus == pytest.approx(row["joints_world_m"], abs=2e-10)
    assert np.array(stiff["tool_with_joint_compliance"]["poses"]["spatial"]["joints_world_m"]) == pytest.approx(
        np.array(row["joints_world_m"]) / 2)
    bending = soft["tool_bending"]["poses"]["spatial"]["total_world_m"]
    assert row["total_world_m"] == pytest.approx(np.array(bending) + row["joints_world_m"])


@pytest.mark.parametrize("k", [[1]*5, [1]*7, [0]*6, [-1]*6, [nan]*6, [inf]*6])
def test_joint_compliance_requires_six_positive_finite_values(k):
    with pytest.raises(ValueError):
        screen(LIMITS, joint_stiffness_nm_rad=k)


def _scales(pairs, radius):
    from projects.manipulator.payload_bending import stiffness_scale_interval
    bending = {pose: {"total_world_m": b} for pose, (b, j) in pairs.items()}
    joints = {pose: {"joints_world_m": j} for pose, (b, j) in pairs.items()}
    return stiffness_scale_interval(bending, joints, radius)


def test_stiffness_sizing_intersects_both_cancelling_and_reinforcing_poses():
    # A: |2 - 3/s| <= 1 gives 1 <= s <= 3.
    # B: |1.5/s| <= 1 gives s >= 1.5.
    pairs = {"a": ([2, 0, 0], [-3, 0, 0]), "b": ([0, 0, 0], [0, 1.5, 0])}
    r = _scales(pairs, 1.)
    assert r["feasible"]
    assert r["min_scale"] == pytest.approx(1.5)
    assert r["max_scale"] == pytest.approx(3.)
    assert (r["min_scale_pose"], r["max_scale_pose"]) == ("b", "a")
    pairs["b"] = ([0, 0, 0], [0, 4, 0])
    assert not _scales(pairs, 1.)["feasible"]


def test_stiffness_sizing_oblique_and_tangent_vectors():
    # At s=1, the parallel components cancel and the perpendicular distance is 3.
    pairs = {"a": ([4, 3, 0], [-4, 0, 0])}
    tangent = _scales(pairs, 3.)
    assert tangent["min_scale"] == tangent["max_scale"] == 1.
    import math
    r = _scales(pairs, math.sqrt(13.))
    assert r["min_scale"] == pytest.approx(2 / 3)
    assert r["max_scale"] == pytest.approx(2.)
    assert not _scales(pairs, 2.9)["feasible"]


def test_zero_joint_translation_and_unattainable_rigid_limit():
    zero = {"a": ([1, 0, 0], [0, 0, 0])}
    r = _scales(zero, 1.)
    assert r["feasible"] and r["min_scale"] == 0 and r["max_scale"] is None
    assert not _scales(zero, .9)["feasible"]
    assert not _scales({"a": ([1, 0, 0], [1, 0, 0])}, 1.)["feasible"]
    assert _scales({"a": ([1, 0, 0], [-1, 0, 0])}, 0.)["min_scale"] == 1.


def test_real_arm_stiffness_sizing_replays_in_forward_model():
    k = [20000, 40000, 30000, 15000, 15000, 10000]
    limit = .0005
    report = screen(LIMITS, **TOOL, section_overrides={"forearm": THIN},
                    joint_stiffness_nm_rad=k, tool_displacement_limit_m=limit)
    for design, factor in (("baseline", 1.42990500635), ("candidate", 1.44903882550)):
        sizing = report[design]["stiffness_sizing"]
        assert sizing["min_scale"] == pytest.approx(factor)
        assert sizing["max_scale"] is None and sizing["min_scale_pose"] == "extended"
        rates = list(sizing["stiffness_at_min_scale_nm_rad"].values())
        peak = screen(LIMITS, **TOOL, section_overrides={"forearm": THIN},
                      joint_stiffness_nm_rad=rates)[design]["tool_with_joint_compliance"]["peak_m"]
        assert peak == pytest.approx(limit, rel=1e-10)


@pytest.mark.parametrize("limit", [-.1, nan, inf])
def test_stiffness_sizing_rejects_invalid_limit(limit):
    with pytest.raises(ValueError, match="displacement"):
        _scales({"a": ([0, 0, 0], [1, 0, 0])}, limit)


def test_stiffness_sizing_requires_reference_springs():
    with pytest.raises(ValueError, match="stiffness"):
        screen(LIMITS, tool_displacement_limit_m=.0005)


def test_single_joint_stiffness_alternatives_replay_with_others_fixed():
    k = [20000, 40000, 30000, 15000, 15000, 10000]
    args = dict(**TOOL, section_overrides={"forearm": THIN})
    limit = .0005
    report = screen(LIMITS, **args, joint_stiffness_nm_rad=k, tool_displacement_limit_m=limit)
    for design in ("baseline", "candidate"):
        options = report[design]["stiffness_sizing"]["single_joint"]
        assert {j for j, v in options.items() if v["feasible"]} == {"j2_shoulder", "j3_elbow"}
        for i, option in enumerate(options.values()):
            if option["feasible"]:
                assert option["min_scale_pose"] == "extended" and option["max_scale"] is None
                for multiplier in (1., .999):
                    changed = k.copy()
                    changed[i] = option["min_stiffness_nm_rad"] * multiplier
                    peak = screen(LIMITS, **args, joint_stiffness_nm_rad=changed)[design][
                        "tool_with_joint_compliance"]["peak_m"]
                    if multiplier == 1.:
                        assert peak == pytest.approx(limit, rel=1e-10)
                    else:
                        assert peak > limit


def test_single_joint_can_have_finite_upper_bound_from_other_joint_cancellation():
    from projects.manipulator.payload_bending import single_joint_intervals
    beam = {"a": {"total_world_m": [0., 0., 0.]}}
    parts = {"a": {"per_joint_world_m": {"one": [-3., 0., 0.], "two": [2., 0., 0.]}}}
    result = single_joint_intervals(beam, parts, {"one": 10., "two": 20.}, 1.)
    assert (result["one"]["min_scale"], result["one"]["max_scale"]) == pytest.approx((1., 3.))
    assert result["one"]["max_stiffness_nm_rad"] == pytest.approx(30.)
    assert (result["two"]["min_scale"], result["two"]["max_scale"]) == pytest.approx((.5, 1.))


@pytest.mark.parametrize("shoulder_rating,elbow_rating,shoulder_k,overloads,displacement_ok", [
    (32, 21, 90000, [], True),
    (30, 18, 90000, ["j2_shoulder", "j3_elbow"], True),
    (32, 21, 40000, [], False),
    (30, 18, 40000, ["j2_shoulder", "j3_elbow"], False),
])
def test_combined_screen_on_supplied_ratings_and_rates(
        shoulder_rating, elbow_rating, shoulder_k, overloads, displacement_ok):
    limits = [10, shoulder_rating, elbow_rating, 5, 8, 5]
    cmd = [sys.executable, "-m", "projects.manipulator.payload", "--limits-nm", *map(str, limits),
           "--tool-mass-kg", ".5", "--tool-com-m", ".08", ".04", "0", "--target-kg", "3",
           "--joint-stiffness-nm-rad", "20000", str(shoulder_k), "30000", "15000", "15000",
           "10000", "--tool-displacement-limit-m", ".0005"]
    result = json.loads(subprocess.check_output(cmd))
    verdict = result["design_screen"]
    assert verdict["passes"] == (not overloads and displacement_ok)
    assert verdict["torque_passes"] == result["target_within_static_limits"] == (not overloads)
    assert verdict["overloaded_joints"] == overloads
    assert verdict["displacement_passes"] == displacement_ok
    assert verdict["displacement_peak_pose"] == "extended"
    assert verdict["displacement_spare_m"] == pytest.approx(.0005 - verdict["displacement_peak_m"])
    for row, limit in zip(result["joint_requirements"], limits, strict=True):
        assert row["limit_nm"] == limit
        assert row["spare_nm"] == pytest.approx(limit - row["required_nm"])
    assert result["stiffness_sizing"]["feasible"]


def test_signed_payload_displacement_allows_positive_lower_bound_and_zero_only():
    from core.assembly.payload import PayloadEnvelope
    from projects.manipulator.payload_bending import combined_payload_interval
    envelope = PayloadEnvelope(True, 0., None, None, None)
    bias = {"folded": {"total_world_m": [2., 0., 0.]}, "extended": {"total_world_m": [0., 0., 0.]}}
    slope = {"folded": {"total_world_m": [-1., 0., 0.]}, "extended": {"total_world_m": [0., .5, 0.]}}
    result = combined_payload_interval(envelope, bias, slope, 1.)
    assert (result["min_payload_kg"], result["max_payload_kg"]) == (1., 2.)
    assert (result["min_pose"], result["max_pose"]) == ("folded", "extended")
    assert not combined_payload_interval(envelope, bias, slope, .1)["feasible"]
    at_zero = {"a": {"total_world_m": [0., 0., 0.]}}
    isolated = combined_payload_interval(envelope, at_zero, {"a": slope["folded"]}, 0.)
    assert isolated["min_payload_kg"] == isolated["max_payload_kg"] == 0.
    assert combined_payload_interval(envelope, at_zero, at_zero, 0.)["max_payload_kg"] is None


@pytest.mark.parametrize("shoulder_k,constraint,expected_max", [
    (90000, "torque", 3.01404559024), (40000, "displacement", 1.85892965997),
])
def test_combined_payload_capacity_replays_on_both_sides(shoulder_k, constraint, expected_max):
    args = dict(**TOOL, joint_stiffness_nm_rad=[20000, shoulder_k, 30000, 15000, 15000, 10000],
                tool_displacement_limit_m=.0005)
    ratings = [10, 32, 21, 5, 8, 5]
    result = screen(ratings, target_kg=0., **args)["combined_payload_interval"]
    assert result["feasible"] and result["min_payload_kg"] == 0.
    assert result["max_constraint"] == constraint and result["max_pose"] == "extended"
    assert result["max_payload_kg"] == pytest.approx(expected_max)
    for delta in (-.0001, .0001):
        repeat = screen(ratings, target_kg=result["max_payload_kg"] + delta, **args)
        assert repeat["combined_payload_interval"] == result
        assert repeat["design_screen"]["passes"] == (delta < 0)


def test_signed_root_corner_bounds_have_different_lower_and_upper_witnesses():
    from projects.manipulator.payload_bending import root_stress_payload_interval
    base = dict(feasible=True, min_payload_kg=0., max_payload_kg=5.,
                min_constraint="nonnegative_payload", max_constraint="torque")
    bias = {"p": {"upper_arm": {"-y,-z": -3., "+y,+z": .5}}}
    slopes = {"p": {"upper_arm": {"-y,-z": 1., "+y,+z": .5}}}
    # -3+m enters the symmetric band at m=1. +.5+.5m leaves it at m=3.
    span = root_stress_payload_interval(base, bias, slopes, 2.)
    assert (span["min_payload_kg"], span["max_payload_kg"]) == (1.,3.)
    assert span["min_corner"]["signed_stress_pa"] == -2. and span["min_corner"]["corner"] == "-y,-z"
    assert span["max_corner"]["signed_stress_pa"] == 2. and span["max_corner"]["corner"] == "+y,+z"
    slopes["p"]["upper_arm"]["-y,-z"] = 0.
    assert not root_stress_payload_interval(base, bias, slopes, 2.)["feasible"]
    assert base["max_payload_kg"] == 5.


def test_asymmetric_root_band_tracks_compression_and_tension_for_negative_slope():
    from projects.manipulator.payload_bending import root_stress_payload_interval

    base = dict(feasible=True, min_payload_kg=0., max_payload_kg=None)
    bias = {"p":{"upper_arm":{"-y,+z":4.}}}
    slopes = {"p":{"upper_arm":{"-y,+z":-2.}}}
    # -1 <= 4 - 2m <= 3, with tension still capped by the symmetric 3 Pa limit.
    bounds = root_stress_payload_interval(base, bias, slopes, 3., tension=5., compression=1.)
    assert (bounds["min_payload_kg"], bounds["max_payload_kg"]) == (.5,2.5)
    assert (bounds["min_corner"]["stress_side"], bounds["min_corner"]["signed_stress_pa"]) == ("tension",3.)
    assert (bounds["max_corner"]["stress_side"], bounds["max_corner"]["signed_stress_pa"]) == ("compression",-1.)
    slopes["p"]["upper_arm"]["-y,+z"] = 0.
    assert not root_stress_payload_interval(base, bias, slopes, 5., tension=3.)["feasible"]


def test_paired_thin_forearm_stress_and_bending_replay_at_matching_poses():
    result = screen([300]*6, target_kg=20., section_overrides={"forearm":THIN},
                    compare_structural_response=True)
    paired = result["paired_structural_response"]
    assert result["delta_link_mass_kg"] == pytest.approx(-.190849956923)
    stress = paired["root_stress_by_link"]["forearm"]
    assert (stress["pose"],stress["corner"]) == ("extended","-y,-z")
    assert stress["delta_magnitude_pa"] == pytest.approx(3900430.979584)
    assert paired["root_stress_by_link"]["upper_arm"]["delta_magnitude_pa"] < 0.
    bending = paired["tool_bending"]
    assert bending["delta_m"] == pytest.approx(68.91783730961e-6)
    for link, witness in paired["root_stress_by_link"].items():
        pose, corner = witness["pose"], witness["corner"]
        isolated = screen([300]*6, target_kg=20., waypoints={pose:result["poses_rad"][pose]},
                          section_overrides={"forearm":THIN}, report_root_corners=True)
        for design in ("baseline", "candidate"):
            value = isolated[design]["root_corner_stresses_pa"][pose][link][corner]
            assert witness[design+"_signed_pa"] == pytest.approx(value)
    with pytest.raises(ValueError,match="section replacement"):
        screen([300]*6, compare_structural_response=True)
