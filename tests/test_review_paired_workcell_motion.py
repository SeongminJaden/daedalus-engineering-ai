import hashlib
import json
import pytest

from scripts.prepare_complex_workcell_motion import build
from scripts.review_paired_workcell_motion import compare
from tests.test_review_app_motion_return import fixture
from tests.test_review_app_cloud_bundle import NOW


def test_declared_pair_and_mismatched_settings():
    bundle, app, cloud, frozen = fixture()
    source, _ = build()
    web = dict(app, track="WEB", run_id="synthetic-web", output_sha256=hashlib.sha256(source).hexdigest())
    r = compare(web, source, bundle, app, cloud, frozen, NOW)
    assert r["status"] == "declared_paired"
    assert all(row["app_minus_web_mm"] > 29 for row in r["motion"].values())
    assert r["separation"]["status"] == "bounded_model"
    assert r["separation"]["app_minus_web_relative_error_mm"] > 29
    assert r["separation"]["web_min_gap_mm"] == pytest.approx(r["separation"]["app_min_gap_mm"])
    json.dumps(r, allow_nan=False)
    assert all("web_worst_time_s" in row for row in r["motion"].values())
    assert max(row["app_minus_web_px"] for row in r["exposure"] if row["status"] == "sampled") > 18
    assert not r["service_provenance_verified"] and not r["spending_authorized"]
    web["settings_sha256"] = "changed"
    assert compare(web, source, bundle, app, cloud, frozen, NOW)["blockers"] == ["unmatched_settings_sha256"]


def test_wrong_track_and_changed_cloud_block():
    bundle, app, cloud, frozen = fixture()
    web = dict(app, track="WEB", run_id="synthetic-web")
    assert compare(app, frozen, bundle, app, cloud, frozen, NOW)["blockers"] == ["track_mismatch"]
    r = compare(web, frozen, bundle, app, cloud + b" ", frozen, NOW)
    assert r["blockers"] == ["cloud_receipt_hash_mismatch"]
