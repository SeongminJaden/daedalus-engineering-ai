import json

import numpy as np
import pytest

from scripts.workcell_cable_dwell import ROOT
from scripts.workcell_cable_jitter import SPAN_MS, bounds, study


def test_witness_and_duration_rule():
    d = study()
    assert d == json.loads((ROOT/"workcell-web-cable-jitter.json").read_bytes())
    w = d["witness_617_ms"]
    for key, expected in (("nominal", 6), ("shifted", 4)):
        hits = [t for t in w[key] if 0 <= t <= w["duration"]]
        assert len(hits) == expected
        assert (hits[-1]-hits[0] >= SPAN_MS) == (expected == 6)
    assert max(abs(np.subtract(w["nominal"], w["shifted"]))) <= .5
    for cases in d["rows"][-1]["cases"].values():
        assert cases["-100"]["span"] == "always"
        assert cases["100"]["span"] == cases["500"]["span"] == "never"
    short = d["rows"][-1]["cases"]["job_400"]["100"]
    assert short["contact"] and short["five_hits"] == "always"


def test_bounds_contain_sampled_extremes():
    with pytest.raises(ValueError):
        bounds(80, 100, 5)
    for hz in (50, 60, 100):
        period = 1000/hz
        for duration in (63.608, 83.936, 84.458, 111.461, 127.94):
            row = bounds(duration, hz, .5)
            for phase in np.arange(32)/32:
                t = (phase+np.arange(-1, 15))*period
                for shift in (-.5, .5):
                    clock = t+shift*np.sign(t-duration/2)
                    hits = clock[(clock >= 0) & (clock <= duration)]
                    assert row["hit_bounds"][0] <= len(hits) <= row["hit_bounds"][1]
                    a, b = row["span_bounds_ms"]
                    assert a-1e-10 <= np.ptp(hits) <= b+1e-10
