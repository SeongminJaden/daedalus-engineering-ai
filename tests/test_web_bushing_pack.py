import json
from pathlib import Path

import pytest

from scripts import pack_web_bushing_candidate as pack
from scripts.prepare_animated_slide import parse


def test_packing_preserves_scene_payloads_and_export(tmp_path):
    result = pack.audit()
    assert result == json.loads(Path("docs/physical_ai/web-bushing-pack-v1.json").read_text())
    assert result["packed_bytes"] < result["source_bytes"] < result["selected_bytes"]
    source, _ = pack.choose.export.candidate()
    selected = pack.choose.clustered(source, result["grid_m"])
    packed = pack.compact(selected, source)
    a, ab = parse(selected)
    b, bb = parse(packed)
    node, = [n for n in a["nodes"] if n.get("name") == pack.choose.bore.NODE]
    old = parse(source)[0]["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]
    for key in ("nodes", "meshes", "animations", "materials", "textures"):
        assert a[key] == b[key]
    for i, (x, y) in enumerate(zip(a["accessors"], b["accessors"], strict=True)):
        if i == old:
            continue
        assert {k: v for k, v in x.items() if k != "bufferView"} == {
            k: v for k, v in y.items() if k != "bufferView"}
        assert view_bytes(a, ab, x) == view_bytes(b, bb, y)
    for x, y in zip(a["images"], b["images"], strict=True):
        assert view_bytes(a, ab, x) == view_bytes(b, bb, y)
    assert pack.export_selected(tmp_path) == result
    with pytest.raises(FileExistsError):
        pack.export_selected(tmp_path)


def view_bytes(doc, data, owner):
    view = doc["bufferViews"][owner["bufferView"]]
    start = view.get("byteOffset", 0)
    return data[start:start + view["byteLength"]]
