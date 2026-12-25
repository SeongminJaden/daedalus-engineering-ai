import json
from pathlib import Path

import pytest

from scripts.audit_workcell_pin_image_samples import audit
from scripts.screen_workcell_capture_times import screen


def test_reject_invalid_times():
    for times in ((), (-.1,), (float("nan"),), (1.01,)):
        with pytest.raises(ValueError, match="times"):
            audit(times)


def test_capture_screen_matches_archive():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-workcell-capture-screen-v1.json"
    report = screen()
    assert report == json.loads(path.read_text())
    assert report["usable_sample_times_s"]["elevated"] == [.375, .40625, .4375, .46875, .5]
    assert report["usable_sample_times_s"]["original"] == [.4375, .46875, .5]
    assert all(not r["passes"] for r in report["rows"] if r["time_s"] == .25 and r["node"] == "pin-01-0")
