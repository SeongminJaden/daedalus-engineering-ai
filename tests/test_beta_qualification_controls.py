import json
from pathlib import Path

from scripts import app_gripper_aperture as aperture
from scripts import qualify_beta_controls as qualify
from scripts.prepare_animated_slide import encode, parse


def test_independent_control_attribution_and_reproduction():
    result = qualify.controls()
    web = result["web"]
    assert web["identity"]["findings"]["camera"]["status"] == "unchanged"
    assert web["shifted_guard"]["findings"]["clearance"] == "outside_screen"
    assert web["shifted_guard"]["findings"]["topology"] == "within_screen"
    assert web["open_guard"]["findings"]["topology"] == "review_topology"
    assert web["open_guard"]["findings"]["camera"]["status"] == "unresolved"
    app = result["app"]
    assert (app["identity"]["aperture"], app["identity"]["height"]) == ("within_screen", "within_screen")
    assert (app["lifted_jaw"]["aperture"], app["lifted_jaw"]["height"]) == ("within_screen", "outside_screen")
    assert (app["missing_tooth"]["aperture"], app["missing_tooth"]["height"]) == ("outside_screen", "within_screen")
    assert result == json.loads(Path("docs/physical_ai/beta-qualification-controls-v1.json").read_bytes())


def test_missing_jaw_is_unresolved():
    source = aperture.fixture()
    doc, raw = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == "jaw-left")["name"] = "unknown"
    result = qualify.app_qualification(encode(doc, raw), source)
    assert result["aperture"] == "within_screen"
    assert result["height"] == "unresolved"
