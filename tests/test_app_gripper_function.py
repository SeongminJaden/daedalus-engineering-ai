import json
from pathlib import Path

from scripts.audit_app_gripper_function import controls, compare
from scripts.app_gripper_aperture import fixture
from scripts.prepare_animated_slide import encode, parse


def test_functional_controls_are_independent_and_reproducible():
    result = controls()
    cases = result["cases"]
    assert not cases["identity"]["review_required"]
    for name, screen in (("reversed_left", "faces"), ("lifted_jaw", "height"),
                         ("missing_tooth", "aperture")):
        assert cases[name]["review_required"]
        assert cases[name]["screens"][screen] == "outside_screen"
        assert sum(s == "outside_screen" for s in cases[name]["screens"].values()) == 1
    assert result == json.loads(Path("docs/physical_ai/app-gripper-function-controls-v1.json").read_bytes())


def test_missing_named_jaw_cannot_qualify():
    source = fixture()
    doc, binary = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == "jaw-left")["name"] = "unidentified"
    result = compare(encode(doc, binary), source)
    assert result["review_required"]
    assert result["screens"]["height"] == result["screens"]["faces"] == "unresolved"
