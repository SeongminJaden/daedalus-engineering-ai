import json
from pathlib import Path

from scripts.web_indexer_camera import controls
from scripts.web_indexer_guard_clearance import moved_guard
from scripts.web_indexer_fixture import fixture


def test_camera_controls_and_archive():
    result = controls()
    assert result["identity"]["status"] == "measured"
    assert all(all(k.split("_to_")[0] == k.split("_to_")[1] for k in row["transitions"])
               for row in result["identity"]["samples"])
    assert any("visible_to_target_miss" in row["transitions"] for row in result["frozen"]["samples"])
    assert result == json.loads(Path("docs/physical_ai/web-indexer-camera-v1.json").read_bytes())


def test_missing_guard_unresolved():
    from scripts.web_indexer_camera import compare
    assert compare(fixture())["status"] == "unresolved"
