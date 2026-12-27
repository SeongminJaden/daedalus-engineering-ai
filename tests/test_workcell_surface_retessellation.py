import json
from pathlib import Path

from scripts import study_workcell_surface_retessellation as study


def test_registered_retessellation():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-surface-retessellation-v1.json").read_text())
    assert actual == recorded
    assert actual["candidate_triangles"] == 4 * actual["source_triangles"]
    assert actual["exact_status"] == "unresolved"
    for direction in ("forward", "reverse"):
        assert actual[direction]["oriented_matches"] == 32
        assert actual[direction]["max_distance_m"] < 1e-7
    assert actual["forward"]["max_absolute_error"] == [0., 0., 0.]
    before, after = actual["app_input_limits"]
    assert after["triangle_instances"] - before["triangle_instances"] == 3 * actual["source_triangles"]
    assert before["conservative_pixels"] == after["conservative_pixels"] == 91136
    assert before["within_conservative_limits"] and after["within_conservative_limits"]


def test_changed_material_after_retessellation():
    material = study.material
    source, _ = material.build()
    name = material.texture.bank.NAMES[0]
    candidate = study.retessellate(source, name)
    doc, binary = material.parse(candidate)
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    mat = doc["materials"][prim["material"]]
    tex = mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    image = doc["textures"][tex]["source"]
    changed = material.replace_image(candidate, image, material.pattern()[:, :, [0, 2, 1]])
    a, ab = material.parse(source)
    b, bb = material.parse(changed)
    result = study.surface.direction(material.binding(a, ab, name), material.binding(b, bb, name), 32, True)
    assert result["scored"] == 32
    assert min(result["mean_absolute_error"][:2]) > 0
    assert result["mean_absolute_error"][2] == 0
