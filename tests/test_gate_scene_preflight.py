import pytest

from scripts import preflight_gate_scene as preflight
from scripts.prepare_animated_slide import parse, encode


def test_full_scene_controls_separate_static_and_task_failures():
    result = preflight.audit()
    assert result["input"]["triangles"] == 499194
    assert result["submission_authorized"] is False
    identity, delayed, shifted = (result["controls"][k] for k in ("identity", "delayed", "shifted_plate"))
    assert identity["static_nodes"] == 147 and identity["local_preflight_passed"]
    assert delayed["static_scene_unchanged"] and not delayed["local_preflight_passed"]
    assert "sampled_gate_overlap" in delayed["task_blockers"]
    assert shifted["task_status"] == "screen_passed" and not shifted["local_preflight_passed"]
    assert shifted["static_comparison"]["changed_surface_nodes"] == ["plate"]
    for name in ("blank_texture", "shifted_uv"):
        control = result["controls"][name]
        assert control["static_scene_unchanged"] and control["task_status"] == "screen_passed"
        assert not control["texture"]["passes"] and not control["local_preflight_passed"]


def test_external_resource_is_rejected():
    doc, binary = parse(preflight.gate.source_blob())
    doc["images"][0]["uri"] = "https://example.invalid/texture.png"
    with pytest.raises(ValueError, match="External"):
        preflight.inspect(encode(doc, binary))


def test_hinge_controls_block_full_scene():
    from scripts import review_gate_hinge as hinge

    reference = preflight.inspect(preflight.gate.source_blob())
    for move_pivot in (False, True):
        screen = preflight.measure(hinge.shifted_control(move_pivot), reference)
        assert not screen["hinge"]["passes"] and not screen["local_preflight_passed"]
        assert screen["hinge"]["axis_inside_pivot_bounds"] is move_pivot
