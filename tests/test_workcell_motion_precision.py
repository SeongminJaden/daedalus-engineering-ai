import json
import os
from pathlib import Path

from scripts import check_workcell_motion_precision as study
from scripts.prepare_animated_slide import parse


def test_static_view_removes_only_animation_metadata():
    animated, _ = study.build()
    doc, data = parse(animated)
    stripped, retained = parse(study.static_view(animated))
    assert "animations" in doc
    assert "animations" not in stripped and retained == data
    assert stripped == {k: v for k, v in doc.items() if k != "animations"}


def test_registered_precision_and_motion():
    path = os.getenv("MOTION_PRECISION_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    assert report["candidates"]["12"]["changed_sign"] == 864
    assert report["candidates"]["14"]["changed_sign"] == 0
    for row in report["candidates"].values():
        assert row["unresolved"] == 0
        assert set(row["tracks"]) == {"pin-00-0", "pin-01-0"}
        assert all(t["status"] == "channel_present" and t["max_error_mm"] == 0
                   for t in row["tracks"].values())
