import json
from pathlib import Path

from scripts.audit_web_thread_motion import audit


def test_helical_advance_and_rotation_only_control():
    report = audit()
    saved = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-thread-motion-v1.json"
    assert report == json.loads(saved.read_text())
    coupled = [r for r in report["rows"] if r["mode"] == "coupled"]
    rotation = [r for r in report["rows"] if r["mode"] == "rotation_only"]
    assert len(coupled) == len(rotation) == 15
    assert min(r["min_radial_gap_mm"] for r in coupled) > .119
    assert all(r["negative_samples"] == 0 for r in coupled)
    assert all(r["negative_samples"] > 0 for r in rotation if r["turn"] in (.25, .5, .75))
    assert all(r["negative_samples"] == 0 for r in rotation if r["turn"] in (0, 1))
    assert report["submission_authorized"] is False
