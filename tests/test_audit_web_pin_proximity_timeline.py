import json
from pathlib import Path

import pytest

from scripts.audit_web_pin_proximity_timeline import audit


def test_registered_timeline_matches_source_control():
    report = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-pin-proximity-timeline-v1.json"
    assert report == json.loads(path.read_text())
    rows = {(r["time_s"], r["node"]): r for r in report["rows"]}
    assert rows[(.25, "pin-00-0")]["source"]["min_mm"] == pytest.approx(4, abs=.001)
    assert rows[(.25, "pin-01-0")]["source"]["min_mm"] == pytest.approx(0, abs=.001)
    assert all(r["held_at_initial"]["min_mm"] == pytest.approx(0, abs=.001) for r in rows.values())


@pytest.mark.parametrize("times", [(), (0, 0), (-.1,), (float("nan"),), (1.1,)])
def test_reject_invalid_times(times):
    with pytest.raises(ValueError):
        audit(times)
