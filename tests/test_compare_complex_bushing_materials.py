import json

import pytest

from scripts import compare_complex_bushing_materials as study
from scripts.prepare_animated_slide import parse, encode
from scripts.check_complex_workcell_bore_resolution import ROOT


def test_material_factor_changes_without_vertex_mutation():
    result = study.control()
    assert result == json.loads((ROOT / "complex-bushing-material-control-v1.json").read_text())
    rows = result["result"]
    assert rows["changed_nodes"] == ["bushing-0-0"]
    assert rows["unassessed_nodes"] == []
    assert rows["nodes"]["bushing-0-0"]["base_color_max_delta"] > 0.1


def test_texture_is_unassessed_and_invalid_factor_rejected():
    name = "complex-workcell-001.glb"
    candidate = study.changed_control(study.source.source_bytes(name))
    doc, binary = parse(candidate)
    node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    pbr = doc["materials"][prim["material"]]["pbrMetallicRoughness"]
    pbr["baseColorTexture"] = dict(index=0)
    assert "bushing-0-0" in study.compare(name, encode(doc, binary))["unassessed_nodes"]
    pbr["baseColorFactor"] = [2, 1, 1, 1]
    with pytest.raises(ValueError, match="base color"):
        study.compare(name, encode(doc, binary))
