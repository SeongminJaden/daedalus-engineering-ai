import numpy as np
import pytest

from scripts import prepare_label_roll_texture_motion as source
from scripts import review_label_roll_texture_motion as review
from scripts.prepare_animated_slide import encode, parse


def test_manifest_rejects_exact_receipt_without_archived_glb(monkeypatch):
    from scripts import beta_input_index

    monkeypatch.setattr(beta_input_index, "web_sources", lambda: {999: source.SOURCE_SHA})
    with pytest.raises(ValueError, match="Previously submitted source bytes"):
        source.manifest()


def test_registered_spatial_texture_and_shift():
    blob = source.build()
    assert source.sha(blob) == source.SOURCE_SHA
    identity = review.compare(blob)
    shifted = review.compare(source.shifted_control(blob))
    assert identity["matched"] == 128 and identity["changed_rgb"] == 0
    assert shifted["matched"] == 128 and shifted["changed_rgb"] > 0
    assert shifted["max_surface_distance_m"] < review.SURFACE_TOL_M


def test_missing_uv_remains_unresolved():
    doc, data = parse(source.build())
    node, = [n for n in doc["nodes"] if n.get("name") == source.SPOOL]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    primitive["attributes"].pop("TEXCOORD_0")
    result = review.compare(encode(doc, data))
    assert result["status"] == "unresolved"


def test_texture_does_not_change_motion_channels():
    original, _ = source.motion_source()
    a, _ = parse(original)
    b, _ = parse(source.build())
    assert a["animations"] == b["animations"]
    assert a["nodes"] == b["nodes"]
    points, uv, image = review.binding(source.build())
    assert points.shape[:2] == uv.shape[:2] and image.shape == (128,256,3)
    assert np.ptp(uv[:,:,0],axis=1).max() < .5
