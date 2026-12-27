import json
from pathlib import Path

import pytest
import trimesh

from scripts import preflight_app_input_limits as pre
from scripts import study_workcell_packed_material as material
from scripts.prepare_animated_slide import parse, encode


def test_scene_instances_and_strict_buffer_validation():
    blob = trimesh.creation.box().export(file_type="glb")
    one = pre.audit(blob)
    assert one["triangle_instances"] == 12 and one["mesh_instances"] == 1
    doc, data = parse(blob)
    scene = doc["scenes"][doc.get("scene", 0)]
    node = next(i for i, n in enumerate(doc["nodes"]) if "mesh" in n)
    doc["nodes"].append(dict(mesh=doc["nodes"][node]["mesh"]))
    scene["nodes"].append(len(doc["nodes"])-1)
    two = pre.audit(encode(doc, data))
    assert two["triangle_instances"] == 24 and two["mesh_instances"] == 2
    prim = doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"][0]
    doc["accessors"][prim["indices"]]["count"] = 999999999
    with pytest.raises(ValueError, match="buffer view"):
        pre.audit(encode(doc, data))


def test_registered_candidate_counts_and_texture_bindings():
    blob, _ = material.build()
    result = pre.audit(blob)
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-packed-material-app-preflight-v1.json").read_text())
    assert result == recorded
    assert result["within_conservative_limits"]
    assert result["triangle_instances"] == 392202
    assert result["conservative_pixels"] >= result["embedded_pixels"]
    assert {r["slot"] for r in result["material_bindings"]} >= {"metallicRoughness", "occlusion"}


def test_unsupported_extensions_and_cycles_refused():
    blob = trimesh.creation.box().export(file_type="glb")
    doc, data = parse(blob)
    doc["extensionsUsed"] = ["unknown"]
    with pytest.raises(ValueError, match="Extension"):
        pre.audit(encode(doc, data))
    del doc["extensionsUsed"]
    root = doc["scenes"][doc.get("scene", 0)]["nodes"][0]
    doc["nodes"][root]["children"] = [root]
    with pytest.raises(ValueError, match="cycle"):
        pre.audit(encode(doc, data))
