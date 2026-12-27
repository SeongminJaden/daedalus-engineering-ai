import json

import pytest

from scripts import review_label_roll_texture_receipt as study
from scripts.prepare_label_roll_texture_motion import build, shifted_control
from tests.test_review_workcell_label_roll import receipt
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def bound(blob, track):
    r = receipt(blob, track)
    r["input_sha256"] = study.SOURCE_SHA
    r["run_id"] = track + "-synthetic"
    return r


def test_bound_texture_and_wrong_input():
    source = build()
    shifted = shifted_control(source)
    r = bound(shifted, "web")
    result = study.review(r, shifted, "web")
    assert result["status"] == "declared_bound"
    assert result["review"]["changed_rgb"] == 61
    assert result["motion"]["status"] == "compared"
    assert all(r["max_error_mm"] == 0 for r in result["motion"]["tracks"].values())
    assert not result["evidence_authenticity_verified"]
    r["input_sha256"] = "0" * 64
    with pytest.raises(ValueError):
        study.review(r, shifted, "web")


def test_pair_requires_matched_settings_and_closed_cloud():
    source = build()
    web, app = bound(source, "web"), bound(source, "app")
    bundle, cloud = inputs()
    raw = json.dumps(cloud).encode()
    app.update(cloud_session_id="a", cloud_run_id=cloud["run_id"], cloud_receipt_sha256=study.sha(raw))
    result = study.pair(web, source, app, source, bundle, raw, NOW)
    assert result["status"] == "declared_pair"
    assert result["web"]["review"]["changed_rgb"] == result["app"]["review"]["changed_rgb"] == 0
    app["settings_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Unmatched"):
        study.pair(web, source, app, source, bundle, raw, NOW)
    app["settings_sha256"] = web["settings_sha256"]
    bundle["hosts"][0]["evidence"]["host_approval"]["verified"] = False
    result = study.pair(web, source, app, source, bundle, raw, NOW)
    assert result["status"] == "review_required" and result["app"]["review"] is None


def test_frozen_motion_is_not_accepted_as_preserved():
    from scripts.prepare_animated_slide import parse, encode
    source = build()
    doc, data = parse(source)
    del doc["animations"]
    frozen = encode(doc, data)
    result = study.review(bound(frozen, "web"), frozen, "web")
    assert result["motion"]["status"] == "review_required"
    assert all(r["status"] != "linear" for r in result["motion"]["tracks"].values())
