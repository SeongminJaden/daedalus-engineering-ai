import json
from pathlib import Path

from scripts.audit_shutter_scene_visibility import audit, classify

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_classification_order():
    assert classify(float("inf"), 0., [0., 1.]) == "target_miss"
    assert classify(2., 1., [0., 1.]) == "scene_blocked"
    assert classify(2., float("inf"), [0., 1.]) == "shutter_blocked"
    assert classify(2., float("inf"), None) == "visible"


def test_scene_samples_match_archive_and_prior_control():
    actual = audit()
    recorded = json.loads((ROOT / "shutter-scene-visibility-v1.json").read_text())
    prior = json.loads((ROOT / "moving-shutter-v1.json").read_text())
    assert actual == recorded
    assert actual["source_sha256"] == prior["source_sha256"]
    for row in actual["rows"]:
        assert sum(row[k] for k in ("outside_frame", "target_miss", "scene_blocked",
                                    "shutter_blocked", "visible")) == row["grid"] ** 2
        if row["grid"] == 5 and row["time_s"] in (.25, .5):
            old = next(r for r in prior["rows"] if r["view"] == row["view"]
                       and r["time_s"] == row["time_s"])
            assert row["target_miss"] == old["target_miss"]
            assert row["shutter_blocked"] + row["scene_blocked"] == old["moving_occluded"]
            assert row["visible"] == old["baseline_visible"] - old["new_occlusion"]
