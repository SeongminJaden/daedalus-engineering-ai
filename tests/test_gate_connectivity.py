import io

import pytest
import trimesh

from scripts import review_gate_connectivity as review
from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode
from scripts.prepare_workcell_gate_transfer import build


def test_open_gate_detected_without_changed_bounds():
    controls = review.controls()
    assert controls["identity"]["changed_nodes"] == []
    damaged = controls["open_gate"]
    assert damaged["changed_nodes"] == ["transfer-gate"]
    assert damaged["output"]["transfer-gate"]["boundary_present"]
    def bounds(blob):
        scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        _, geom = scene.graph["transfer-gate"]
        return scene.geometry[geom].bounds.tolist()
    assert bounds(build("synchronized")) == bounds(review.damaged_control())


def test_receipt_binding_and_external_resources():
    blob = build("synchronized")
    receipt = dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                   source_sha256=gate.SOURCE_SHA256, output_sha256=gate.sha(blob),
                   settings_sha256=gate.sha(b"test"), run_id="control", build="synthetic")
    assert not review.review_web(receipt, blob)["service_provenance_verified"]
    with pytest.raises(ValueError, match="receipt"):
        review.review_web(receipt, blob + b"x")
    doc, binary = parse(blob)
    doc["buffers"][0]["uri"] = "https://example.invalid/data.bin"
    with pytest.raises(ValueError, match="External"):
        review.inspect(encode(doc, binary))


def test_app_rejects_unbound_cloud(monkeypatch):
    monkeypatch.setattr(review, "measure", lambda _: pytest.fail("Unbound measurement"))
    result = review.review_app({}, dict(track="APP", cloud_receipt_sha256="wrong"), b"{}", b"", "unused")
    assert result["measurement"] is None and result["status"] == "review_required"
