from fractions import Fraction
import json
import math

from projects.manipulator import embodiment_fixture_section_support_tolerance as s


def test_reports_match_frozen_inputs_and_check_neighbor():
    archive = json.loads((s.ref.ROOT/"embodiment-fixture-section-support-tolerance-v1.json").read_bytes())
    assert archive == json.loads(json.dumps(s.study()))
    assert all(r["passes"] for r in archive["loss_cases"]["0.05"].values())
    assert sum(r["passes"] for r in archive["loss_cases"]["0.1"].values())==3
    required = Fraction(archive["required_effective_nm_rad"])
    minimum = archive["minimum_nominal_nm_rad"]
    assert Fraction(math.nextafter(minimum, -math.inf))*9/10 < required <= Fraction(minimum)*9/10
    loss = archive["maximum_supported_loss_fraction"]
    actual = 1-required/Fraction(archive["nominal_nm_rad"])
    assert Fraction(loss) <= actual < Fraction(math.nextafter(loss, math.inf))


def test_entire_tolerance_interval_and_rigid_upper_bound():
    report=s.screen({"limited":(9.,9.5)},10.,.1)
    assert report["minimum_nominal_nm_rad"] is None
    assert report["maximum_supported_loss_fraction"] is None
    assert not report["loss_cases"]["0.1"]["limited"]["passes"]
