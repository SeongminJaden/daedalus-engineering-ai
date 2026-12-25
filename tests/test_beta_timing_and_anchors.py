import numpy as np
import pytest

from scripts.audit_app_metric_anchors import align_translation, audit
from scripts.audit_web_timewarp_control import controls


def test_timewarp_preserves_but_changes_overlap():
    rows = controls()
    assert rows["identity"]["recall"] == 1
    assert rows["delayed"]["missed_s"] > 0
    assert rows["advanced"]["spurious_s"] > 0
    assert rows["delayed"]["source_sha256"] == rows["identity"]["source_sha256"]


def test_disjoint_metric_anchors():
    r = audit()
    assert r["anchor_count"] == 4 and r["heldout_count"] == 8
    assert r["correction_mm"] == pytest.approx([-10., 0., 0.])
    assert r["uncorrected_max_mm"] == pytest.approx(10.)
    assert r["corrected_max_mm"] < 1e-8
    with pytest.raises(ValueError):
        align_translation(np.empty((0, 3)), np.empty((0, 3)))
