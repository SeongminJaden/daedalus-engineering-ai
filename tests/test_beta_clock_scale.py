import numpy as np
import pytest

from scripts.audit_app_metric_scale import audit, scale_fit
from scripts.audit_web_clip_clock import compare, shortened
from scripts.prepare_complex_workcell_motion import build


def test_clock_normalization_does_not_hide_duration_change():
    src, _ = build()
    result = compare(shortened(src))
    assert result["supplied_span_s"] == .5
    assert all(r["phase_error_mm"] < 1e-8 for r in result["tracks"].values())
    assert all(r["seconds_error_mm"] > 0 for r in result["tracks"].values())


def test_scale_fit_uses_disjoint_metric_reference():
    r = audit()
    assert r["fitted_scale"] == pytest.approx(1/1.1)
    assert r["uncorrected_max_mm"] > 1
    assert r["corrected_max_mm"] < 1e-8
    with pytest.raises(ValueError):
        scale_fit(np.zeros((1, 3)), np.zeros((1, 3)))
