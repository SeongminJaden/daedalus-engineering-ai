import json

import numpy as np
import pytest

from scripts import prepare_workcell_label_roll as case
from scripts import screen_workcell_label_roll_camera as camera
from scripts.prepare_animated_slide import parse


def test_base_preserved_and_exported_clearance():
    blob = case.build()
    source, original = parse(case.SOURCE.read_bytes())
    result, binary = parse(blob)
    assert binary[:len(original)] == original
    for key in ("nodes", "meshes", "materials", "accessors", "bufferViews"):
        assert result[key][:len(source[key])] == source[key]
    assert result["scenes"][0]["nodes"][:len(source["scenes"][0]["nodes"])] == source["scenes"][0]["nodes"]
    record = case.manifest(blob)
    assert record["output_sha256"] == camera.SOURCE_SHA
    assert 19 < record["conservative_radial_clearance_um"] < 20
    assert record["input_limits"]["triangles"] == 505338
    assert record["hypothetical_app_payload"]["hypothetical_payload_bytes"] > 0
    assert not record["live_job_list_verified"] and not record["submission_authorized"]


def test_packet_verification_rejects_changed_bytes(tmp_path):
    blob = case.build()
    (tmp_path / "workcell-label-roll.glb").write_bytes(blob + b"changed")
    (tmp_path / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="Changed"):
        case.verify(tmp_path)


def test_camera_views_have_different_bore_lip_visibility():
    result = camera.audit()
    assert result["views"]["overhead"]["clear_samples"] == 0
    assert result["views"]["oblique"]["clear_samples"] == 9
    assert all(s["blocked_by"] == "label-roll-arbor" for s in result["views"]["overhead"]["samples"])
    json.dumps(result, allow_nan=False)
