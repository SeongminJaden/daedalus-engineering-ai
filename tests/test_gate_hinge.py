from scripts import review_gate_hinge as hinge
from scripts.prepare_animated_slide import parse, encode


def test_hinge_controls_separate_attachment_from_placement():
    r = hinge.controls()
    assert r["identity"]["passes"] and r["identity"]["axis_inside_pivot_bounds"]
    assert not r["detached"]["axis_inside_pivot_bounds"]
    assert not r["detached"]["passes"]
    assert r["shifted_assembly"]["axis_inside_pivot_bounds"]
    assert not r["shifted_assembly"]["passes"]
    assert abs(r["detached"]["placement_error_mm"] - 30) < 1e-6


def test_external_resources_refused_before_loading():
    doc, binary = parse(hinge.gate.source_blob())
    doc["images"][0]["uri"] = "https://example.invalid/image.png"
    r = hinge.measure(encode(doc,binary))
    assert r["status"] == "unresolved" and not r["passes"]
