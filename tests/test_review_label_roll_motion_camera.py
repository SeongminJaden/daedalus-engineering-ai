from scripts import review_label_roll_motion_camera as review
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_label_roll_motion import build


def test_identity_and_frozen_camera_controls():
    result = review.controls()
    assert result["identity"]["status"] == "compared"
    assert all(r["lost_visible"] == r["gained_visible"] == r["unresolved"] == 0
               for rows in result["identity"]["views"].values() for r in rows)
    frozen = result["frozen"]["views"]
    assert frozen["overhead"][0]["lost_visible"] == 16
    assert frozen["oblique"][-1]["gained_visible"] == 9
    assert frozen["along_slot"][0]["lost_visible"] == 7


def test_missing_fixture_or_extra_animation_is_unresolved():
    motion, _ = build()
    doc, binary = parse(motion)
    node, = [n for n in doc["nodes"] if n.get("name") == "label-roll-arbor"]
    node["name"] = "missing-arbor"
    assert review.compare(encode(doc, binary))["status"] == "unresolved"
    doc, binary = parse(motion)
    doc["animations"][0]["channels"][0]["target"]["path"] = "rotation"
    assert review.compare(encode(doc, binary))["reason"] == "changed_channel_contract"
