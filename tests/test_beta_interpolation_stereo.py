import pytest

from scripts.audit_app_stereo_baseline import audit
from scripts.audit_web_interpolation import compare, step_control
from scripts.prepare_complex_workcell_motion import TRACKS, build


def test_step_interpolation_has_discontinuities():
    source, _ = build()
    name = list(TRACKS)[1]
    assert compare(source)["tracks"][name]["max_jump_mm"] == 0
    row = compare(step_control(source))["tracks"][name]
    assert row["max_jump_mm"] == pytest.approx(30., abs=1e-5)
    assert row["max_error_mm"] == pytest.approx(30., abs=1e-5)


def test_stereo_baseline_sensitivity():
    rows = audit()["rows"]
    assert all(r["max_error_mm"] < 1e-8 for r in rows if r["second_view_x_offset_px"] == 0)
    narrow, wide = (next(r for r in rows if r["baseline_m"] == b and r["second_view_x_offset_px"] == .5)
                    for b in (.05, .5))
    assert narrow["max_error_mm"] > wide["max_error_mm"] * 5
