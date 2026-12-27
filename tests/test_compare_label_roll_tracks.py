import json

import pytest

from scripts import compare_label_roll_tracks as study
from scripts.review_label_roll_texture_mips import reduced_control
from scripts.prepare_label_roll_texture_motion import build
from scripts.review_label_roll_texture_receipt import sha
from tests.test_label_roll_texture_receipt import bound
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def evidence(web_blob, app_blob):
    web, app = bound(web_blob, "web"), bound(app_blob, "app")
    bundle, cloud = inputs()
    raw = json.dumps(cloud).encode()
    app.update(cloud_session_id="a", cloud_run_id=cloud["run_id"], cloud_receipt_sha256=sha(raw))
    return web, web_blob, app, app_blob, bundle, raw, NOW


def test_matched_tracks_keep_distinct_measurements():
    source = build()
    args = evidence(source, reduced_control(5))
    result = study.compare(*args)
    assert result["status"] == "declared_comparison"
    assert result["web"]["attenuated_source_visible_probe_ids"] == []
    assert 19 in result["app"]["attenuated_source_visible_probe_ids"]
    assert result["app_minus_web"]["max_root_motion_error_mm"] == 0
    assert not result["evidence_authenticity_verified"]
    args[2]["settings_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Unmatched"):
        study.compare(*args)


def test_missing_cloud_evidence_never_compares():
    source = build()
    args = list(evidence(source, source))
    args[4] = None
    result = study.compare(*args)
    assert result["status"] == "review_required" and result["blockers"]
    assert "app_minus_web" not in result
