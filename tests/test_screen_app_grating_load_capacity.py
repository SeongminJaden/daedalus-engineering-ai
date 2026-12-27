import pytest
from scripts import screen_app_grating_load_capacity as study


def test_linear_scaling_and_governing():
    m = dict(schema="daedalus.app_grating_bending_stress.v1", source_sha256="a", output_sha256="b",
             rows=[dict(x_m=1, stress_first_moments_nm=[1, 0], source=dict(peak_abs_pa=10),
                        returned=dict(peak_abs_pa=20)),
                   dict(x_m=2, stress_first_moments_nm=[0, 1], source=dict(peak_abs_pa=25),
                        returned=dict(peak_abs_pa=5))])
    result = study.capacity(m, 100)
    assert result["governing"]["source"]["load_multiplier"]["source"] == 4
    assert result["governing"]["returned"]["load_multiplier"]["returned"] == 5
    assert result["rows"][0]["relative_capacity_change"] == -.5
    for allowable in (0, -1, float("nan"), True):
        with pytest.raises(ValueError):
            study.capacity(m, allowable)


def test_unbound_app_withholds_capacity():
    r = study.review({}, {}, b"{}", b"invalid", "2026-12-27T00:00:00Z", 100)
    assert r["status"] == "review_required" and r["measurement"] is None
