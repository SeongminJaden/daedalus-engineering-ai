import numpy as np
import pytest

from scripts import prepare_workcell_label_roll_motion as source
from scripts import audit_label_roll_motion as audit
from scripts.prepare_animated_slide import encode, parse


def test_motion_identity_and_frozen_control():
    motion, static = source.build()
    identity = audit.compare(motion)
    frozen = audit.compare(static)
    assert identity["status"] == "compared"
    assert all(r["max_error_mm"] == 0 for r in identity["tracks"].values())
    assert frozen["status"] == "review_required"
    assert max(r["max_error_mm"] for r in frozen["tracks"].values()) >= 65 - 1e-4
    assert all(r["status"] == "static_without_channel" for r in frozen["tracks"].values())


def test_source_clearance_and_unsupported_rotation():
    motion, _ = source.build()
    screen = audit.source_screen()
    assert screen["shaft_radial_surface_margin_um"] > 19
    assert all(0.99 < v < 1.01 for v in screen["min_jaw_spool_x_gap_mm"].values())
    assert screen["min_moving_pedestal_y_gap_mm"] > 20
    doc, binary = parse(motion)
    doc["animations"][0]["channels"][0]["target"]["path"] = "rotation"
    assert audit.compare(encode(doc, binary))["status"] == "review_required"


def test_manifest_pins_and_changed_source_rejected():
    motion, static = source.build()
    manifest = source.manifest(motion, static)
    assert manifest["motion_sha256"] == source.sha(motion)
    assert manifest["animation"]["additional_accessor_bytes"] == 360
    assert manifest["input_limits"]["below_reference_limits"]
    with pytest.raises(ValueError, match="Changed static"):
        source.manifest(motion, static + b"x")


def test_interior_keyframe_error_is_measured():
    motion, _ = source.build()
    doc, binary = parse(motion)
    channel = doc["animations"][0]["channels"][0]
    sampler = doc["animations"][0]["samplers"][channel["sampler"]]
    accessor = doc["accessors"][sampler["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    data = bytearray(binary)
    values = np.frombuffer(data, dtype="<f4", count=3*accessor["count"], offset=offset).reshape(-1, 3)
    values[3, 0] += .002
    result = audit.compare(encode(doc, bytes(data)))
    row = result["tracks"]["label-roll-spool"]
    assert 1.999 < row["max_error_mm"] < 2.001 and row["worst_time_s"] == .75
