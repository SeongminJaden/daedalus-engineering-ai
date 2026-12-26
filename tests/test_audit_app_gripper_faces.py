import json
from pathlib import Path

from scripts import audit_app_gripper_faces as faces
from scripts import app_gripper_aperture as aperture
from scripts.prepare_animated_slide import encode, parse


def test_reversed_winding_is_distinct_from_aperture():
    source = aperture.fixture()
    reversed_blob = faces.reversed_left(source)
    result = faces.compare(reversed_blob, source)
    assert all(r["status"] == "within_screen" for r in aperture.compare(reversed_blob, source)["sections"])
    assert all(r["status"] == ("outside_screen" if r["jaw"] == "jaw-left" else "within_screen")
               for r in result["rows"])
    assert faces.controls() == json.loads(Path("docs/physical_ai/app-gripper-faces-controls-v1.json").read_bytes())


def test_missing_jaw_remains_unresolved():
    source = aperture.fixture()
    doc, binary = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == "jaw-left")["name"] = "other"
    assert faces.compare(encode(doc, binary), source)["status"] == "unresolved"
