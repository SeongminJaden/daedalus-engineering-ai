import json

from scripts import review_label_roll_motion_receipts as paired
from scripts.prepare_workcell_label_roll_motion import build, sha, MOTION_SHA
from tests.test_review_workcell_label_roll import receipt
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def inputs_for_test():
    motion, frozen = build()
    web, app = receipt(motion, "web"), receipt(frozen, "app")
    web.update(input_sha256=MOTION_SHA, run_id="synthetic-web")
    app.update(input_sha256=MOTION_SHA, run_id="synthetic-app")
    bundle, cloud = inputs()
    raw = json.dumps(cloud).encode()
    app.update(cloud_session_id="a", cloud_run_id=cloud["run_id"], cloud_receipt_sha256=sha(raw))
    return web, motion, bundle, app, raw, frozen, NOW


def test_declared_pair_and_frozen_control():
    args = inputs_for_test()
    result = paired.compare(*args)
    assert result["status"] == "declared_paired" and not result["spending_authorized"]
    assert result["web_status"] == "compared" and result["app_status"] == "review_required"
    assert result["tracks"]["label-roll-spool"]["app_minus_web_mm"] > 64.99


def test_settings_and_cloud_mismatch_block_pairing():
    args = inputs_for_test()
    args[3]["settings_sha256"] = "0"*64
    assert "unmatched_settings_sha256" in paired.compare(*args)["blockers"]
    args = inputs_for_test()
    changed = (*args[:4], args[4]+b" ", *args[5:])
    assert paired.compare(*changed)["status"] == "review_required"
    args[2]["hosts"][0]["evidence"]["host_approval"]["verified"] = False
    assert paired.compare(*args)["status"] == "review_required"


def test_paired_camera_distinguishes_frozen_control():
    result = paired.compare(*inputs_for_test(), camera=True)
    camera = result["camera"]
    assert camera["web_status"] == camera["app_status"] == "compared"
    first = camera["views"]["overhead"][0]
    assert first["web_lost_visible"] == 0
    assert first["app_lost_visible"] == 16
    assert first["app_unresolved"] == 0


def test_paired_jaw_sync_retains_unresolved_static_return():
    result = paired.compare(*inputs_for_test(), jaw_sync=True)
    assert result["jaw_sync"]["web"]["max_error_mm"] == 0
    assert result["jaw_sync"]["app"]["status"] == "unresolved"
    assert result["jaw_sync"]["app"]["max_error_mm"] is None
