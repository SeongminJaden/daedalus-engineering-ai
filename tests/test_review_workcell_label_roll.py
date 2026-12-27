import json

import pytest

from scripts import review_workcell_label_roll as study
from tests.test_review_app_planned_receipt import inputs
from tests.test_review_app_cloud_bundle import NOW


def receipt(blob, track):
    return dict(schema="daedalus.beta_run_receipt.v1", track=track, status="completed",
                input_sha256=study.SOURCE_SHA, output_sha256=study.sha(blob),
                run_id="synthetic-run", build="synthetic", preset="synthetic",
                receipt_reference="synthetic", settings_sha256=study.sha(b"settings"),
                quoted_credits=0, posted_debit=0, elapsed_seconds=1)


def test_margin_sign_and_missing_nodes():
    identity = study.compare(study.control("identity"))
    shifted = study.compare(study.control("shifted"))
    missing = study.compare(study.control("missing"))
    assert identity["margin_delta_um"] == 0 and identity["lost_positive_bound"] is False
    assert shifted["source"]["margin_um"] > 19 and shifted["candidate"]["margin_um"] < 0
    assert shifted["lost_positive_bound"] is True
    assert missing["candidate"]["status"] == "unresolved" and missing["lost_positive_bound"] is None


def test_camera_controls_detect_removed_occluder():
    identity = study.compare(study.control("identity"), camera=True)
    removed = study.compare(study.control("no_arbor"), camera=True)
    assert all(v["lost_visible"] == v["gained_visible"] == v["unresolved"] == 0
               for v in identity["camera"]["views"].values())
    assert removed["camera"]["views"]["overhead"]["gained_visible"] == 16
    assert removed["camera"]["views"]["oblique"]["gained_visible"] == 7
    assert removed["candidate"]["status"] == "unresolved"


def test_receipts_and_closed_cloud_binding():
    blob = study.control("identity")
    web = receipt(blob, "web")
    assert study.review_web(web, blob)["review"]["lost_positive_bound"] is False
    web["posted_debit"] = 1
    with pytest.raises(ValueError, match="Reconcile"):
        study.review_web(web, blob)
    bundle, cloud = inputs()
    raw = json.dumps(cloud).encode()
    app = receipt(blob, "app")
    app.update(cloud_session_id="a", cloud_run_id=cloud["run_id"], cloud_receipt_sha256=study.sha(raw))
    result = study.review_app(app, blob, bundle, raw, NOW, axial=True)
    assert result["status"] == "declared_bound" and not result["spending_authorized"]
    assert result["review"]["axial"]["lost_positive_bound"] is False
    with pytest.raises(ValueError, match="hash"):
        study.review_app(app, blob, bundle, raw + b" ", NOW)
    bundle["hosts"][0]["evidence"]["host_approval"]["verified"] = False
    assert study.review_app(app, blob, bundle, raw, NOW)["review"] is None


def test_bound_ridge_control_exposes_midplane_blind_spot():
    blob = study.control("ridge")
    result = study.review_web(receipt(blob, "web"), blob, axial=True)["review"]
    assert result["candidate"]["margin_um"] > 19
    assert result["lost_positive_bound"] is False
    assert result["axial"]["candidate"]["radial_surface_margin_um"] < -30
    assert result["axial"]["lost_positive_bound"] is True
