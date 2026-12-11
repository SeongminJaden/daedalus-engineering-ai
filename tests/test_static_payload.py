"""Analytical holding limits of the two-link planar arm, with gravity along -Y."""

from math import acos, inf, nan, pi

import pytest

from core.assembly import STANDARD_GRAVITY, static_payload_envelope
from projects.robotic_arm.arm import build_arm


DENSITY = 2810.0
G = STANDARD_GRAVITY
# Compute both hollow-section masses directly from the drawing dimensions.
M1 = DENSITY * .30 * (.020 * .040 - .016 * .036)
M2 = DENSITY * .25 * (.016 * .032 - .012 * .028)
LIMITS = {"shoulder": 12., "elbow": 8.}


@pytest.mark.parametrize("margin", [1., 1.5])
def test_horizontal_shoulder_includes_both_links_and_torque_margin(margin):
    result = static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS,
                                     DENSITY, margin=margin)
    own_moment = G * (.15 * M1 + .425 * M2)
    expected = (LIMITS["shoulder"] / margin - own_moment) / (.55 * G)
    assert result.feasible
    assert result.min_payload_kg == 0
    assert result.max_payload_kg == pytest.approx(expected)
    assert result.limiting_joint == "shoulder"
    assert result.limiting_pose == "reach"
    assert result.accepts(0.)
    assert result.accepts(result.max_payload_kg)
    assert not result.accepts(expected + 1e-5)


def test_reversed_horizontal_forearm_limits_a_set_of_poses():
    # At the second station only the forearm points along -X.
    poses = {"park": [pi / 2, 0.], "return": [pi / 2, pi / 2], "lift": [0., pi / 2]}
    result = static_payload_envelope(build_arm(), poses, {"elbow": 2., "shoulder": 20.},
                                     DENSITY)
    assert result.max_payload_kg == pytest.approx(2. / (.25 * G) - M2 / 2)
    assert (result.limiting_pose, result.limiting_joint) == ("return", "elbow")


def test_counterbalancing_payload_can_require_a_positive_minimum():
    # Elbow at x=0.15 m, tool at x=-0.10 m. The payload opposes self-weight.
    poses = {"folded": [pi / 3, 2 * pi / 3]}
    result = static_payload_envelope(build_arm(), poses, {"shoulder": .08, "elbow": 8.},
                                     DENSITY)
    own_moment = G * (.075 * M1 + .025 * M2)
    assert result.feasible
    assert result.min_payload_kg == pytest.approx((own_moment - .08) / (.10 * G))
    assert result.max_payload_kg == pytest.approx((own_moment + .08) / (.10 * G))
    assert not result.accepts(0.)
    assert result.accepts(own_moment / (.10 * G))


def test_vertical_arm_has_no_gravity_payload_moment():
    result = static_payload_envelope(build_arm(), {"park": [pi / 2, 0.]}, LIMITS, DENSITY)
    assert result.feasible
    assert result.min_payload_kg == 0
    assert result.max_payload_kg is None
    assert result.accepts(1000.)


def test_payload_above_shoulder_cannot_relieve_excess_self_weight():
    angle = acos(.25 / .30)
    poses = {"overhead": [angle, pi - angle]}
    result = static_payload_envelope(build_arm(), poses, {"shoulder": .01, "elbow": 8.},
                                     DENSITY)
    assert not result.feasible
    assert result.min_payload_kg is None
    assert result.max_payload_kg is None
    assert not result.accepts(0.)


@pytest.mark.parametrize("pose", [[0.], [0., 2.61], [nan, 0.], [0., inf]])
def test_invalid_joint_coordinates(pose):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"invalid": pose}, LIMITS, DENSITY)


@pytest.mark.parametrize("limits", [
    {"shoulder": 12.},
    {**LIMITS, "wrist": 1.},
    {**LIMITS, "elbow": -1.},
    {**LIMITS, "elbow": nan},
    {**LIMITS, "shoulder": inf},
])
def test_invalid_joint_limits(limits):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, limits, DENSITY)


@pytest.mark.parametrize("shoulder,wrist,expected_joint,passes", [
    (25, 6, "j2_shoulder", False),
    (30, 6, "j5_wrist_pitch", False),
    (30, 8, "j3_elbow", True),
])
def test_six_axis_design_tradeoff(shoulder, wrist, expected_joint, passes):
    from projects.manipulator.payload import screen

    result = screen([10, shoulder, 18, 5, wrist, 5])
    assert result["limiting_joint"] == expected_joint
    assert result["target_within_static_limits"] is passes


@pytest.mark.parametrize("margin", [0., .9, inf, nan])
def test_invalid_margin(margin):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS,
                                DENSITY, margin=margin)
