import json

from scripts.audit_web_thread_return_clearance import compare, controls
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_thread_animation import animated


def test_controls_and_archive():
    result = controls()
    assert result["identity"]["status"] == "within_screen"
    assert result["identity"]["max_gap_error_mm"] < 1e-8
    assert result["frozen_translation"]["status"] == "outside_screen"
    assert result["frozen_translation"]["max_gap_error_mm"] > .1
    from pathlib import Path
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-thread-return-clearance-v1.json"
    assert result == json.loads(archive.read_bytes())


def test_missing_nut_is_unresolved():
    source, _ = animated()
    doc, data = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == "thread-nut-0")["name"] = "unknown"
    assert compare(encode(doc, data), source)["status"] == "unresolved"


def test_changed_nut_geometry_frame_is_measured():
    source, _ = animated()
    doc, data = parse(source)
    next(n for n in doc["nodes"] if n.get("name") == "thread-nut-0")["translation"] = [0, .0003, 0]
    result = compare(encode(doc, data), source)
    assert result["status"] == "outside_screen"
