import json
import struct
import zipfile

import pytest

from scripts import audit_app_input_limits as audit


def glb(doc):
    data = json.dumps(doc).encode()
    data += b" " * (-len(data) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 20 + len(data), len(data), 0x4E4F534A) + data


def test_scene_instances_and_invalid_primitives():
    doc = dict(scenes=[dict(nodes=[0])], nodes=[dict(children=[1, 2]), dict(mesh=0), dict(mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])],
               accessors=[dict(count=6), dict(count=9)])
    result = audit.inspect_glb(glb(doc))
    assert result["triangles"] == 6 and result["scene_nodes"] == 3
    doc["meshes"][0]["primitives"][0]["mode"] = 5
    with pytest.raises(ValueError, match="triangle primitives"):
        audit.inspect_glb(glb(doc))
    doc["meshes"][0]["primitives"][0]["mode"] = 4
    doc["nodes"][2]["children"] = [0]
    with pytest.raises(ValueError, match="cyclic"):
        audit.inspect_glb(glb(doc))


def test_invalid_header_and_hash():
    with pytest.raises(ValueError):
        audit.inspect_glb(b"glTF")
    with pytest.raises(ValueError):
        audit.inspect_glb(glb({}) + b"x")
    with pytest.raises(ValueError, match="identity"):
        audit.check(dict(file="bad.glb", sha256="bad", bytes=0), b"", "test")


def test_registered_workcell_bytes_and_texture_dimensions():
    with zipfile.ZipFile(audit.DATA / "app-workcell-001.zip") as archive:
        manifest = json.loads(archive.read("manifest.json"))
        rows = [audit.check(c, archive.read(c["file"]), "workcell") for c in manifest["cases"]]
    assert len(rows) == 18 and all(r["below_reference_limits"] for r in rows)
    textured = [r for r in rows if r["texture_count"]]
    assert len(textured) == 6
    assert all(r["texture_pixels"] == sum(w * h for w, h in r["image_dimensions"]) for r in textured)
