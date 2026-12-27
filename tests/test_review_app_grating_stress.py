import numpy as np
import pytest
from scripts import review_app_grating_stress as study


def test_uncoupled_section_and_invalid_load():
    sec = dict(iz_m4=2., iy_m4=4., iyz_m4=0., centroid_yz_m=[0., 0.])
    outer = np.array([[-1., -1.], [-1., 1.], [1., 1.], [1., -1.]])
    assert study.stress(sec, outer, [2., 4.])["peak_abs_pa"] == 2.
    with pytest.raises(ValueError):
        study.stress(sec, outer, [float("nan"), 1.])


def test_identity_and_axis_rotation():
    blob = study.bending.tube.build()
    a = study.compare(blob)
    b = study.compare(study.bending.rotated_control())
    assert all(abs(r["relative_peak_change"]) < 1e-12 for r in a["rows"])
    assert any(abs(r["relative_peak_change"]) > .05 for r in b["rows"])


def test_unbound_app_never_measures():
    r = study.review({}, {}, b"{}", b"invalid", "2026-12-27T00:00:00Z")
    assert r["status"] == "review_required" and r["measurement"] is None
