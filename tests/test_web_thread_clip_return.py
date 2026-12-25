import json
from pathlib import Path

from scripts.audit_web_thread_clip_return import compare, controls
from scripts.prepare_web_thread_animation import animated


def test_motion_controls_detect_lost_channels():
    result = controls()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-thread-clip-controls-v1.json"
    assert result == json.loads(archive.read_text())
    assert result["identity"]["status"] == "within_screen"
    assert result["frozen_rotation"]["status"] == "outside_screen"
    assert result["frozen_rotation"]["max_angle_deg"] > 179
    assert result["frozen_translation"]["status"] == "outside_screen"
    assert result["frozen_translation"]["max_position_mm"] > 1.49


def test_invalid_clip_is_unresolved():
    source, _ = animated()
    assert compare(b"not a GLB", source)["status"] == "unresolved"
