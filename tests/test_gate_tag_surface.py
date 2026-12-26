from scripts import sample_gate_tag_surface as surface
from scripts import review_gate_label_texture as texture
from scripts.prepare_animated_slide import parse, encode


def test_surface_controls_distinguish_subdivision_from_damage():
    controls = surface.controls()
    assert controls["identity"]["passes"] and controls["identity"]["mean_rgb_error"] == 0
    assert controls["subdivided"]["passes"] and controls["subdivided"]["max_patch_mae"] < .01
    assert not texture.measure(surface.subdivided_control())["passes"]
    for key in ("blank", "shifted_uv"):
        assert controls[key]["status"] == "measured" and not controls[key]["passes"]


def test_unsupported_sampler_and_transform_are_unresolved():
    doc, binary = parse(surface.gate.source_blob())
    doc["samplers"] = [dict(wrapS=33071)]
    doc["textures"][0]["sampler"] = 0
    result = surface.measure(encode(doc, binary))
    assert result["status"] == "unresolved" and not result["passes"]
    del doc["textures"][0]["sampler"]
    node = next(n for n in doc["nodes"] if n.get("name") == texture.NODE)
    node["translation"] = [0, 1, 0]
    assert surface.measure(encode(doc, binary))["status"] == "unresolved"
