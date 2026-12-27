import json
from pathlib import Path

import numpy as np
import pytest

from scripts import study_workcell_packed_material as study


def test_channel_semantics_and_missing_maps():
    uv = np.array([[.25, .25], [1.25, .25]])
    img = np.array([[[20, 80, 160], [50, 90, 180]],
                    [[30, 100, 200], [60, 110, 220]]], dtype=np.uint8)
    got = study.sample(uv, img, img, (.5, .25, .8))
    assert got[0] == pytest.approx([80/255*.5, 160/255*.25, 1+.8*(20/255-1)])
    assert got[1] == pytest.approx(got[0])
    assert study.sample(uv, None, None, (1., 1., 1.)) == pytest.approx(np.ones((2, 3)))


def test_packed_controls_match_recorded_report():
    report = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-packed-material-v1.json").read_text())
    assert report == recorded
    identity, swap, missing = report["rows"]
    assert identity["changed_samples"] == [0, 0, 0]
    assert swap["changed_samples"][0] > 0 and swap["changed_samples"][2] == 0
    assert missing["changed_samples"][:2] == [0, 0] and missing["changed_samples"][2] > 0


def test_unrelated_file_is_unresolved():
    assert study.review(b"not a GLB")["status"] == "unresolved"


def test_reordered_triangles_preserve_material_correspondence():
    source, _ = study.build()
    doc, binary = study.parse(source)
    name = study.texture.bank.NAMES[0]
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    acc = doc["accessors"][prim["indices"]]
    view = doc["bufferViews"][acc["bufferView"]]
    offset = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    raw = bytearray(binary)
    indices = np.frombuffer(raw, dtype="<u4", count=acc["count"], offset=offset).reshape(-1, 3)
    indices[:] = np.roll(indices, 1, axis=0)[:, [1, 2, 0]]
    candidate = study.encode(doc, bytes(raw))
    assert study.compare(source, candidate)["changed_samples"] == [0, 0, 0]
    indices[0] = indices[0, ::-1].copy()
    with pytest.raises(ValueError, match="correspondence"):
        study.compare(source, study.encode(doc, bytes(raw)))
    node["translation"] = [1., 0., 0.]
    with pytest.raises(ValueError, match="identity scene-root"):
        study.compare(source, study.encode(doc, binary))


def test_missing_material_and_uv_are_measured_per_node():
    source, _ = study.build()
    doc, binary = study.parse(source)
    name = study.texture.bank.NAMES[0]
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    del prim["material"]
    del prim["attributes"]["TEXCOORD_0"]
    result = study.compare(source, study.encode(doc, binary), per_node=True)
    assert result["nodes"][name]["changed_samples"][2] > 0
    assert all(not any(row["changed_samples"]) for key, row in result["nodes"].items() if key != name)
