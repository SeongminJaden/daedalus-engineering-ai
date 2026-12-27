import math
import pytest

from scripts import review_app_grating_bending as study


def test_rectangular_section_matches_analytic_moments():
    length, w, h, t = study.tube.dimensions()
    part = study.mesh(study.tube.build())
    result = study.section(part, .23*length)
    iy = (h*w**3-(h-2*t)*(w-2*t)**3)/12
    iz = (w*h**3-(w-2*t)*(h-2*t)**3)/12
    assert result["iy_m4"] == pytest.approx(iy, rel=2e-6)
    assert result["iz_m4"] == pytest.approx(iz, rel=2e-6)
    assert abs(result["iyz_m4"]) < 1e-15


def test_rotation_changes_axes_without_changing_principal_moments():
    d = study.controls()
    a = d["identity"]["rows"][0]["source"]
    b = d["rotated_10deg"]["rows"][0]["returned"]
    assert b["area_m2"] == pytest.approx(a["area_m2"], rel=2e-6)
    assert b["principal_m4"] == pytest.approx(a["principal_m4"], rel=2e-6)
    assert abs(b["iyz_m4"]) > 1e-8
    assert abs(b["iy_m4"]-a["iy_m4"]) > 1e-8


def test_unbound_app_has_no_measurement():
    result = study.review({}, {}, b"{}", b"invalid", "2026-12-27T00:00:00Z")
    assert result["status"] == "review_required" and result["measurement"] is None
