import json
from pathlib import Path

import pytest

from scripts import review_web_high_detail_receipt as study


def test_receipt_rejects_wrong_track_hash_and_overspend_before_review():
    raw = study.source_bytes(study.SOURCE)
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=study.sha(raw), output_sha256=study.sha(raw),
                   run_id="local", build="local", preset="local", receipt_reference="local",
                   settings_sha256=study.sha(b"settings"), quoted_credits=1,
                   posted_debit=1, elapsed_seconds=1)
    assert study.bind(receipt, raw) == raw
    for changed in (dict(track="app"), dict(input_sha256=study.sha(b"other")),
                    dict(output_sha256=study.sha(b"other")), dict(posted_debit=2),
                    dict(settings_sha256=""), dict(receipt_reference="")):
        with pytest.raises(ValueError):
            study.bind(dict(receipt, **changed), raw)


def test_saved_controls_separate_fit_and_camera():
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    controls = json.loads((root / "web-high-detail-receipt-controls-v1.json").read_bytes())
    identity, shifted = (controls[k]["review"] for k in ("identity", "shifted"))
    assert identity["bore"]["changed_decisions"] == 0
    assert identity["topology"]["changed_surface_count"] == 0
    assert shifted["bore"]["changed_decisions"] == 6
    assert shifted["topology"]["changed_surface_count"] == 1
    assert shifted["camera"]["transitions"] == identity["camera"]["transitions"]
    assert shifted["camera"]["max_paired_visible_depth_error_mm"] > 0
    assert not shifted["service_provenance_verified"]


def test_draft_one_fit_witness_and_refuse_inconsistent_packet():
    import copy
    root = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    controls = json.loads((root / "web-high-detail-receipt-controls-v1.json").read_bytes())
    identity, shifted = (controls[k]["review"] for k in ("identity", "shifted"))
    assert study.draft_bore_issue(identity) is None
    draft = study.draft_bore_issue(shifted)
    assert draft["witness"]["node"] == "bushing-0-0"
    assert draft["witness"]["source_um"] > 0 > draft["witness"]["supplied_um"]
    assert not draft["submission_authorized"]
    bad = copy.deepcopy(shifted)
    bad["bore"]["changed_fit_samples"].pop()
    with pytest.raises(ValueError, match="Incomplete"):
        study.draft_bore_issue(bad)


def test_bound_support_acceleration():
    with pytest.raises(ValueError, match="finite horizontal"):
        study.review({}, b"", support_accel_xz=[float("nan"), 0])
    packet = study.control(support_accel_xz=[4, 0], support_direction_xz=[1, 0])["review"]
    support = packet["bushing_support"]
    assert support["source_sha256"] == packet["source_sha256"]
    assert support["candidate_sha256"] == packet["output_sha256"]
    assert support["candidate"]["projected_load_margin_mm"] < support["candidate"]["projected_com_support_margin_mm"]
    assert support["candidate"]["acceleration_interval_m_s2"]["max_m_s2"] > 0
    assert packet["service_provenance_verified"] is False


def test_support_draft_requires_bound_lost_capability():
    from scripts.screen_workcell_bushing_support import compare, shifted
    support = compare(shifted([-.04, 0, 0]), direction_xz=[1, 0])
    packet = dict(schema="daedalus.web_high_detail_review.v1", track="web", run_id="synthetic",
                  build="synthetic", settings_sha256=study.sha(b"control"),
                  source_sha256=support["source_sha256"], output_sha256=support["candidate_sha256"],
                  bushing_support=support)
    draft = study.draft_support_issue(packet, 8)
    assert draft["candidate_interval"]["max_m_s2"] < 8 < draft["source_interval"]["max_m_s2"]
    assert not draft["submission_authorized"]
    assert study.draft_support_issue(packet, 4) is None
    with pytest.raises(ValueError, match="positive acceleration"):
        study.draft_support_issue(packet, float("nan"))
    with pytest.raises(ValueError, match="Bound directional"):
        study.draft_support_issue(dict(packet, output_sha256=study.sha(b"changed")), 8)
