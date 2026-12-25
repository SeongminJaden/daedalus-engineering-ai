import json
from pathlib import Path

import pytest

from scripts.audit_web_event_camera import audit, event_times
from scripts.audit_web_joint_visibility import audit as joint
from scripts.audit_web_pin_timing import events
from scripts.audit_web_single_pin_channel import drop_channel
from scripts.prepare_complex_workcell_motion import build


def test_source_event_schedule_and_invalid_events():
    source, _ = build()
    times = event_times(events(source, .015))
    assert len(times) == 9 and times[0] == 0 and times[-1] == 1
    assert times[1] == pytest.approx(.125) and times[-2] == pytest.approx(.875)
    with pytest.raises(ValueError):
        event_times(dict(intervals_s={}))
    with pytest.raises(ValueError):
        joint(source, [0, 0])


def test_event_samples_detect_missing_channel():
    source, _ = build()
    report = audit(drop_channel(source, "pin-01-0"))
    assert report["status"] == "measured"
    assert report["supplied_events"]["intervals_s"]["pin-01-0"] == []
    assert all(not v["supplied"] for v in report["visibility"]["joint_ready_times_s"].values())


def test_source_event_archive_reproduces():
    source, _ = build()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-event-camera-source-v1.json"
    assert json.loads(json.dumps(audit(source), allow_nan=False)) == json.loads(path.read_text())
