import json

import numpy as np
import pytest

from scripts.encoder_frequency import COUNTS, NOMINAL, ROOT, SLOTS, observe


def test_half_open_window_and_continuous_state():
    arcs = np.arange(SLOTS)[:, None] + np.array([.1, .6])
    for offset, extra in ((-25, -1), (0, 0), (25, 0), (26, 1)):
        result = observe(arcs, NOMINAL+offset, phase=.5, turns=2)
        assert result["samples"] == 2*SLOTS*128+extra
        assert result["signed_count"] == 2*COUNTS
        assert result["invalid_transitions"] == 0
    assert observe(arcs, NOMINAL+25, phase=.5, turns=2)["last_gap_periods"] == 1
    with pytest.raises(ValueError):
        observe(arcs, NOMINAL, phase=1)


def test_frequency_archive_pairs():
    rows = json.loads((ROOT/"encoder-web-615-frequency.json").read_bytes())["rows"]
    assert len(rows) == 20
    for exposure in (4.39, 5.):
        source, returned = [[r for r in rows if r["scene"] == key and r["exposure_us"] == exposure]
                            for key in ("source", "job_615")]
        assert len(source) == len(returned) == 5
        for a, b in zip(source, returned, strict=True):
            assert a["frequency_hz"] == b["frequency_hz"]
            assert a["samples"] == b["samples"]
            assert 0 < b["last_gap_periods"] <= 1
            assert a["signed_count"] == 100*COUNTS
            assert a["signed_count"]-b["signed_count"] == 2*b["invalid_transitions"] > 0
        assert [r["deficit"] for r in returned] == (
            [400, 2, 2, 2, 2] if exposure == 4.39 else [800, 368, 366, 360, 372])
