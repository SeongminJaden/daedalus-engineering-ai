import json
from pathlib import Path

from scripts.audit_web_thread_keyframes import controls, key_times, compare
from scripts.prepare_web_thread_animation import animated


def test_keyframe_controls_reproduce_and_detect_subsample_spike():
    result = controls()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-thread-keyframe-controls-v1.json"
    assert result == json.loads(path.read_text())
    assert result["identity"]["status"] == "within_screen"
    assert result["uniform_spike"]["status"] == "within_screen"
    assert result["keyed_spike"]["status"] == "outside_screen"
    assert result["keyed_spike"]["max_angle_deg"] > 29.99
    assert .0625 in result["keyed_spike"]["key_times"]


def test_invalid_keyframes_are_unresolved():
    source, _ = animated()
    assert compare(b"bad", source)["status"] == "unresolved"
    assert len(key_times(source)) == 5
