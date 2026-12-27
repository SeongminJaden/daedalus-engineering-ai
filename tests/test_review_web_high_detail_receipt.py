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
