import json

import pytest

from scripts import estimate_app_input_payload as estimate


def test_mip_chain_and_invalid_dimensions():
    assert estimate.mip_pixels(4, 2) == 8 + 2 + 1
    assert estimate.mip_pixels(3, 1) == 3 + 1
    with pytest.raises(ValueError):
        estimate.mip_pixels(0, 4)


def test_unique_accessors_and_texture_entries():
    doc = dict(scenes=[dict(nodes=[0, 1])], nodes=[dict(mesh=0), dict(mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])],
               accessors=[dict(count=3, componentType=5126, type="VEC3"),
                          dict(count=3, componentType=5123, type="SCALAR")],
               textures=[dict(source=0)])
    result = estimate.payload(doc, [(4, 2)])
    assert result == dict(unique_meshes=1, unique_accessors=2, packed_accessor_bytes=42,
                          rgba8_full_mip_bytes=44, hypothetical_payload_bytes=86)


def test_archive_reproducible_with_local_stress_inputs():
    report = estimate.audit()
    saved = json.loads((estimate.limits.DATA / "app-input-payload-v1.json").read_text())
    assert report["cases"][:18] == saved["cases"][:18]
    for actual, expected in zip(report["cases"][18:], saved["cases"][18:], strict=True):
        if actual.get("status") != "bytes_unavailable":
            assert actual == expected
