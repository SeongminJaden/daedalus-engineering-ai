import json
from pathlib import Path

from scripts.prepare_animated_slide import parse
from scripts.prepare_web_occlusion_workcell import SCREEN, audit, prepare, proposal, digest


def test_screen_is_the_only_new_node_and_animation_is_preserved():
    source, control = prepare()
    a, _ = parse(source)
    b, _ = parse(control)
    assert a["animations"] == b["animations"]
    assert len(a["nodes"]) == len(b["nodes"])+1
    assert a["nodes"][-1]["name"] == SCREEN
    assert a["nodes"][:-1] == b["nodes"]
    p = proposal()
    assert p["source_sha256"] == digest(source)
    assert not p["source_matches"] and not p["submission_authorized"]


def test_source_visibility_and_omission_control():
    report = json.loads(json.dumps(audit()))
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-occlusion-control-v1.json"
    assert report == json.loads(path.read_text())
    rows = {r["view"]:r["transitions"] for r in report["rows"]}
    assert rows["elevated"] == {"occluded_to_visible":25}
    assert rows["original"].get("visible_to_visible") == 21


def test_return_audit_distinguishes_missing_screen():
    from scripts.audit_web_occlusion_return import compare

    source, omission = prepare()
    same = compare(source, views=("elevated",))
    missing = compare(omission, views=("elevated",))
    assert same["rows"][0]["transitions"] == {"occluded_to_occluded":25}
    assert missing["rows"][0]["transitions"] == {"occluded_to_visible":25}
