import numpy as np
import pytest

from scripts.screen_workcell_bushing_support import acceleration_controls, acceleration_direction, acceleration_interval, clipped_area, controls, envelope_controls, inspect, shifted, source_bytes, SOURCE


def test_rectangle_clipping():
    triangle = np.array([[0., 0.], [2., 0.], [0., 2.]])
    assert clipped_area(triangle, [0., 0.], [1., 1.]) == pytest.approx(1.)
    assert clipped_area(triangle, [3., 3.], [4., 4.]) == 0.


def test_seating_and_edge_controls():
    cases = controls()["cases"]
    assert cases["identity"]["candidate"]["state"] == "seated"
    assert cases["identity"]["candidate"]["supported_fraction"] == pytest.approx(1.)
    assert cases["floating"]["candidate"]["signed_gap_mm"] == pytest.approx(.5)
    assert cases["floating"]["candidate"]["state"] == "floating"
    assert cases["penetrating"]["candidate"]["state"] == "penetrating"
    edge = cases["edge"]["candidate"]
    assert edge["state"] == "partial_seat" and edge["supported_fraction"] == pytest.approx(.685242, abs=1e-6)
    assert cases["identity"]["candidate"]["projected_com_support_margin_mm"] == pytest.approx(26, abs=.001)
    assert edge["projected_com_support_margin_mm"] == pytest.approx(10, abs=.001)
    overhang = cases["overhang"]["candidate"]
    assert overhang["state"] == "partial_seat" and overhang["supported_fraction"] > 0
    assert overhang["projected_com_support_margin_mm"] == pytest.approx(-10, abs=.001)
    assert cases["floating"]["candidate"]["projected_com_support_margin_mm"] is None
    assert cases["penetrating"]["candidate"]["projected_com_support_margin_mm"] is None
    assert inspect(shifted([-1., 0., 0.]), .01)["state"] == "unsupported"


def test_invalid_tolerance_fails_closed():
    with pytest.raises(ValueError):
        inspect(source_bytes(SOURCE), float("nan"))


def test_acceleration_load_line_and_tip_control():
    cases = acceleration_controls()["cases"]
    stationary = cases["stationary"]["candidate"]
    assert stationary["projected_load_margin_mm"] == pytest.approx(stationary["projected_com_support_margin_mm"])
    edge = cases["edge_accelerating"]["candidate"]
    high = cases["edge_high_acceleration"]["candidate"]
    assert edge["projected_load_margin_mm"] > 0 > high["projected_load_margin_mm"]
    assert high["required_friction_ratio"] == pytest.approx(8/9.80665)
    assert high["supported_fraction"] == pytest.approx(edge["supported_fraction"])
    assert inspect(shifted([0, .0005, 0]), .01, [4, 0])["projected_load_margin_mm"] is None
    with pytest.raises(ValueError):
        inspect(source_bytes(SOURCE), .01, [float("nan"), 0])


def test_directional_acceleration_envelope():
    # Unit square with COM 1 m above the plane.
    faces = np.array([[1., 0., -1.], [-1., 0., 0.], [0., 1., -1.], [0., -1., 0.]])
    interval = acceleration_interval(faces, np.array([.5, .5]), 1., acceleration_direction([3, 0]))
    assert interval["min_m_s2"] == 0
    assert interval["max_m_s2"] == pytest.approx(9.80665/2)
    recovery = acceleration_interval(faces, np.array([2., .5]), 1., acceleration_direction([1, 0]))
    assert recovery["min_m_s2"] == pytest.approx(9.80665)
    assert recovery["max_m_s2"] == pytest.approx(2*9.80665)
    assert acceleration_interval(faces, np.array([2., .5]), 1., acceleration_direction([-1, 0])) is None
    with pytest.raises(ValueError):
        acceleration_direction([0, 0])
    cases = envelope_controls()["cases"]
    edge = cases["edge_positive"]["candidate"]["acceleration_interval_m_s2"]
    assert edge["min_m_s2"] == 0 < edge["max_m_s2"]
    assert cases["overhang_positive"]["candidate"]["acceleration_interval_m_s2"] is None
