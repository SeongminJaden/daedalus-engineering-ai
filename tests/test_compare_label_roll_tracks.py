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


def test_extended_comparison_preserves_jaw_witness():
    from tests.test_label_roll_jaw_clearance import shifted_jaw

    result = study.compare(*evidence(build(), shifted_jaw()), extended=True)
    assert result["status"] == "declared_comparison"
    assert result["web"]["lost_jaw_separation"] == []
    assert result["app"]["lost_jaw_separation"] == ["label-roll-jaw-right"]
    assert result["app_minus_web"]["min_jaw_gap_mm"] < -59
    assert all(v == 0 for v in result["app_minus_web"]["component_counts"].values())


def test_extended_missing_cloud_blocks_comparison():
    args = list(evidence(build(), build()))
    args[5] = None
    result = study.compare(*args, extended=True)
    assert result["status"] == "review_required" and "app_minus_web" not in result


def test_extended_cue_loss_retains_appearance_witnesses():
    from scripts.prepare_label_roll_texture_motion import shifted_control

    source = build()
    result = study.compare(*evidence(source, shifted_control(source)), extended=True)
    assert result["status"] == "declared_comparison"
    assert result["web"]["lost_visible_cue_occurrences"] == 0
    assert result["app"]["lost_visible_cue_occurrences"] > 0
    assert result["app"]["cue_loss_reasons"]["appearance"] > 0
    assert result["app"]["cue_loss_reasons"]["visibility"] == 0


def test_optional_surface_gap_preserves_track_difference():
    from scripts.review_label_roll_surface_gap import shifted_jaw_control

    result = study.compare(*evidence(build(), shifted_jaw_control()), surface_gap=True)
    assert result["status"] == "declared_comparison"
    assert result["app_minus_web"]["sampled_surface_gap_mm"]["label-roll-jaw-right"] < -.9
    assert abs(result["app_minus_web"]["sampled_surface_gap_mm"]["label-roll-jaw-left"]) < 1e-8
