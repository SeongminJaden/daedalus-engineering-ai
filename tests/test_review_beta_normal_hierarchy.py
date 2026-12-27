import numpy as np
import pytest

from scripts import review_beta_normal_hierarchy as study


def test_normal_controls_match_at_robot_mesh_scale():
    result = study.controls()
    for track in ("web", "app"):
        identity = result["tracks"][track]["identity"]
        altered = result["tracks"][track]["direct_transform"]
        assert identity["status"] == altered["status"] == "sampled"
        assert identity["max_distance_mm"] < 1e-8
        assert identity["max_normal_angle_deg"] < 1e-7
        assert altered["max_normal_angle_deg"] > 1
    assert result["service_result_verified"] is False


def test_receipt_and_normal_guards():
    with pytest.raises(ValueError):
        study.unit(np.zeros((1, 3)))
    with pytest.raises((ValueError, KeyError)):
        study.review_web({}, b"invalid")
    result = study.review_app({}, {}, b"{}", b"invalid", "2026-12-27T00:00:00Z")
    assert result["status"] == "review_required" and result["measurement"] is None


def test_bound_web_identity_and_distant_geometry():
    source, _ = study.source_fixture("web")
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=study.fixture.sha(source), output_sha256=study.fixture.sha(source),
                   run_id="synthetic", build="synthetic", preset="synthetic", receipt_reference="control",
                   settings_sha256="0"*64, posted_debit=0, quoted_credits=0, elapsed_seconds=0)
    result = study.review_web(receipt, source)
    assert result["measurement"]["max_normal_angle_deg"] < 1e-7
    with pytest.raises(ValueError):
        study.review_web(dict(receipt, output_sha256="0"*64), source)
    doc, data = study.parse(source)
    parent, = [n for n in doc["nodes"] if n.get("name") == "synthetic-scaled-fixture"]
    parent["translation"][0] += 1.
    shifted = study.encode(doc, data)
    result = study.compare(source, shifted, "bushing-0-0")
    assert result["status"] == "unresolved"
    assert result["max_normal_angle_deg"] is None


def test_missing_explicit_normals_is_unresolved():
    source, manifest = study.source_fixture("app")
    doc, data = study.parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == manifest["target"]]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    del primitive["attributes"]["NORMAL"]
    result = study.measure_return(source, study.encode(doc, data), manifest["target"])
    assert result["status"] == "unresolved" and result["max_normal_angle_deg"] is None
