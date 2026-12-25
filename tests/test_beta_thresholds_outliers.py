import pytest

from scripts.audit_app_anchor_outliers import audit
from scripts.audit_web_lift_thresholds import controls


def test_outlier_changes_mean_but_not_median():
    rows = audit()["results"]
    assert rows["clean"]["mean"]["heldout_max_mm"] < 1e-8
    assert rows["one_bad_anchor"]["mean"]["heldout_max_mm"] == pytest.approx(10.)
    assert rows["one_bad_anchor"]["coordinate_median"]["heldout_max_mm"] < 1e-8
    assert max(rows["one_bad_anchor"]["coordinate_median"]["anchor_residuals_mm"]) == pytest.approx(40.)


def test_threshold_sweep_preserves_identity_and_detects_timing():
    rows = controls()
    assert [r["threshold_mm"] for r in rows["identity"]["rows"]] == [5., 15., 25.]
    assert all(r["recall"] == 1 for r in rows["identity"]["rows"])
    assert all(r["missed_s"] > 0 for r in rows["delayed"]["rows"])
    assert all(r["spurious_s"] > 0 for r in rows["advanced"]["rows"])
