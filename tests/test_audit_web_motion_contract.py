import json
from pathlib import Path

from scripts.audit_web_motion_contract import controls, inspect
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def test_contract_controls_and_translation_blind_spot():
    result = controls()
    assert result["identity"]["supplied"]["status"] == "within_contract"
    assert len(result["frozen"]["supplied"]["missing"]) == 2
    assert result["rotated"]["supplied"]["extra"] == [
        dict(node="pin-00-0", path="rotation", count=1)]
    assert all(r["max_error_mm"] == 0 for r in result["rotated_translation_only"].values())
    assert result == json.loads(Path("docs/physical_ai/web-motion-contract-controls-v1.json").read_bytes())


def test_duplicate_and_nonroot_targets_do_not_pass():
    source, _ = build()
    doc, binary = parse(source)
    clip, = doc["animations"]
    channel = clip["channels"][0]
    clip["channels"].append(dict(channel))
    assert inspect(encode(doc, binary))["extra"][0]["count"] == 1
    clip["channels"].pop()
    target = channel["target"]["node"]
    parent = next(i for i,n in enumerate(doc["nodes"]) if i != target and not n.get("children"))
    doc["nodes"][parent]["children"] = [target]
    assert inspect(encode(doc, binary))["invalid"]
    doc["animations"].append(clip)
    assert inspect(encode(doc, binary))["status"] == "unresolved"
