import json
from pathlib import Path

import pytest

from scripts import workcell_cable_polling as poll


def test_poll_period_bound():
    assert poll.minimum_poll_hz(3, 1) == 500
    assert poll.minimum_poll_hz(2.999, 1) == 501
    assert poll.minimum_poll_hz(1, 1) is None
    with pytest.raises(ValueError):
        poll.minimum_poll_hz(2, -1)


def test_archived_corners():
    report = poll.report()
    assert report == json.loads(Path("docs/physical_ai/workcell-web-400-cable-polling.json").read_text())
    covered = {(r["tilt_deg"], r["packet_size"], r["delay_ms"]) for r in report["rows"]
               if r["covered_at_500hz"]}
    assert covered == {(0, n, d) for n in (1, 2, 4) for d in (0, 1, 3)} | {(1.25, 1, 0), (1.25, 1, 1)}
