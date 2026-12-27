import numpy as np
import pytest
from scripts import screen_app_grating_combined_load as study


def test_axial_force_shifts_both_extremes():
    sec = dict(area_m2=2., iz_m4=2., iy_m4=4., iyz_m4=0., centroid_yz_m=[0., 0.])
    outer = np.array([[-1., -1.], [-1., 1.], [1., 1.], [1., -1.]])
    r = study.extremes(sec, outer, 6., [2., 4.])
    assert r["min_pa"] == 1 and r["max_pa"] == 5
    c = study.extremes(sec, outer, -6., [2., 4.])
    assert c["min_pa"] == -5 and c["max_pa"] == -1
    with pytest.raises(ValueError):
        study.extremes(sec, outer, float("nan"), [1., 0.])


def test_identity_rotation_and_unbound_app():
    cases = study.controls()["cases"]
    assert all(abs(r["relative_peak_change"]) < 1e-12 for r in cases["identity"]["rows"])
    assert any(abs(r["relative_peak_change"]) > .01 for r in cases["rotated_10deg"]["rows"])
    r = study.review({}, {}, b"{}", b"invalid", "2026-12-27T00:00:00Z")
    assert r["status"] == "review_required" and r["measurement"] is None
