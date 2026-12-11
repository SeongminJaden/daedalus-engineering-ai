"""Raw GLB fixtures for texture binding and image-header checks."""

import base64
import io
import json
import struct

from PIL import Image
import pytest

from core.texture_audit import audit


def png(size):
    stream = io.BytesIO()
    Image.new("RGB", size).save(stream, format="PNG")
    return stream.getvalue()


def glb(doc, data=b""):
    def chunk(kind, content, pad):
        content += pad * (-len(content) % 4)
        return struct.pack("<I4s", len(content), kind) + content

    body = chunk(b"JSON", json.dumps(doc).encode(), b" ")
    if data:
        body += chunk(b"BIN\0", data, b"\0")
    return struct.pack("<4sII", b"glTF", 2, len(body) + 12) + body


def scene(image):
    return dict(asset={"version": "2.0"}, images=[image], textures=[{"source": 0}],
                materials=[{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}],
                meshes=[{"primitives": [{"attributes": {"COLOR_0": 0}},
                                        {"material": 0, "attributes": {"TEXCOORD_0": 1}}]}])


def test_mixed_scene_and_repeated_draco_bindings():
    data = png((1, 1))
    doc = scene({"bufferView": 0, "mimeType": "image/png"})
    doc["buffers"] = [{"byteLength": 4 + len(data)}]
    doc["bufferViews"] = [{"buffer": 0, "byteOffset": 4, "byteLength": len(data)}]
    doc["meshes"][0]["primitives"].append({
        "material": 0, "attributes": {"TEXCOORD_0": 1, "COLOR_0": 0},
        "extensions": {"KHR_draco_mesh_compression": {"attributes": {"TEXCOORD_0": 0}}}})
    record = audit(glb(doc, b"test" + data))
    assert record["mesh_count"] == 1
    assert record["primitive_count"] == 3
    assert record["mixed_scene"] and record["mixed_primitive_count"] == 1
    assert record["draco_count"] == 1
    assert record["color_0_count"] == record["base_color_texture_count"] == 2
    assert record["one_pixel_count"] == 2
    assert record["missing_uv_count"] == record["unresolved_count"] == 0


def test_non_square_inline_image_and_overridden_uv():
    doc = scene({"uri": "data:image/png;base64," + base64.b64encode(png((8, 1))).decode()})
    texture = doc["materials"][0]["pbrMetallicRoughness"]["baseColorTexture"]
    texture["extensions"] = {"KHR_texture_transform": {"texCoord": 2}}
    record = audit(glb(doc))
    assert record["mixed_scene"] and record["mixed_primitive_count"] == 0
    assert record["primitives"][1]["resolution_px"] == [8, 1]
    assert record["primitives"][1]["uv"] == "TEXCOORD_2"
    assert record["missing_uv_count"] == 1
    assert record["one_pixel_count"] == 0


@pytest.mark.parametrize("uri", ["https://example.invalid/image.png", "../image.png"])
def test_uris_remain_unresolved(uri, monkeypatch):
    monkeypatch.setattr(Image, "open", lambda *_a, **_kw: pytest.fail("external image read"))
    doc = scene({"uri": uri})
    assert audit(glb(doc))["unresolved_count"] == 1
    doc["images"] = [{"bufferView": 0}]
    doc["buffers"] = [{"uri": uri, "byteLength": 100}]
    doc["bufferViews"] = [{"buffer": 0, "byteLength": 100}]
    assert audit(glb(doc))["unresolved_count"] == 1


def test_truncated_image_and_negative_reference():
    doc = scene({"bufferView": 0})
    doc["buffers"] = [{"byteLength": 3}]
    doc["bufferViews"] = [{"buffer": 0, "byteLength": 4}]
    with pytest.raises(ValueError, match="exceeds"):
        audit(glb(doc, b"abc"))
    doc["textures"][0]["source"] = -1
    with pytest.raises(ValueError, match="images index"):
        audit(glb(doc))
    with pytest.raises(ValueError, match="complete"):
        audit(glb(doc)[:-1])
