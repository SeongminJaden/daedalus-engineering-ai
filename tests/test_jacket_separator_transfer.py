import json

import numpy as np
import pytest

from scripts.jacket_separator_transfer import DATA, calibrate, study, summarize


def test_fixed_budget_and_strict_alert():
    threshold = calibrate([16.,15.,17.])
    assert threshold == 10.
    result = summarize(np.array([[14.,13.],[10.,9.]]),threshold)
    assert result["clear_alerts_by_pose"] == [0,1]
    assert result["obstructed_alerts_by_pose"] == [1,2]
    for invalid in ([],[5.],[float("nan")]):
        with pytest.raises(ValueError):
            calibrate(invalid)


def test_local_candidate_cannot_change_calibration():
    archived = json.loads((DATA/"jacket-separator-transfer-v1.json").read_bytes())
    control = study(DATA/"jacket-separator-001.glb")
    assert len(control["views"]) == 2 and len(control["offsets_xz_mm"]) == 13
    for local,web in zip(control["views"],archived["views"],strict=True):
        assert local["limit_px2"] == pytest.approx(web["limit_px2"],abs=1e-8)
        assert local["candidate"]["obstructed_alerts"] == local["source"]["obstructed_alerts"] == 0
        assert local["worst_candidate_detection_margin_px2"] < 0
        assert web["worst_source_headroom_px2"] > 1
        assert web["worst_candidate_detection_margin_px2"] > 17
        assert web["candidate"]["clear_alerts"] == web["trials"] == 3120
        assert web["candidate"]["min_alerts_per_pose"] == 240
