import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_interpolation import QUINTIC, SEPTIC, profile, study


def test_extrema_and_shifted_clocks():
    result = study()
    path = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-interpolation.json"
    assert result==json.loads(path.read_text())
    for row in result["cases"]:
        length = row["ramp_mm"]
        p = QUINTIC if length==30 else SEPTIC
        pitch = row["speed_mm_s"]/row["hz"]
        xs = np.linspace(490,660,34001)
        for phase in (0,.13,.5,.93):
            nodes = np.arange(25+pitch*phase,1125,pitch)
            trace = np.interp(xs,nodes,profile(nodes,length,p))
            largest = np.max(abs(trace-profile(xs,length,p)))
            assert largest <= row["any_phase_bound_mm"]
            if phase==0:
                assert largest==pytest.approx(row["aligned_max_mm"],abs=1e-8)
        assert min(row["clearance_lower_mm"].values())>.018


def test_bound_scales_quadratically():
    rows = study()["cases"]
    for slow,fast in zip(rows[::2],rows[1::2],strict=True):
        assert slow["any_phase_bound_mm"]==pytest.approx(16*fast["any_phase_bound_mm"])
