import json
from pathlib import Path

import numpy as np
import pytest
from numpy.polynomial import Polynomial

from scripts.workcell_probe_ramps import archive, peaks, PARENT


def test_polynomial_extrema_and_area():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-ramps.json").read_text())
    assert data["parent_sha256"] == PARENT
    control = archive("workcell-web-400-probe-correction.json",PARENT)
    p = data["lift_mm"]*Polynomial([0,0,0,10,-15,6])
    for row in data["cases"]:
        length = row["ramp_mm"]
        assert row["breakpoints_mm"] == [25,540-length,540,610,610+length,1125]
        assert row["lift_integral_mm2"] == pytest.approx(2*length*p.integ()(1)+70*p(1))
        for sample in row["peaks"]:
            assert sample==peaks(length,sample["axial_mm_s"],data["lift_mm"])
            for order,key in enumerate(("velocity_mm_s","acceleration_mm_s2","jerk_mm_s3"),1):
                derivative = p.deriv(order)
                points = [0,1]+[x for x in derivative.deriv().roots() if 0<x<1]
                peak = max(abs(derivative(np.array(points))))/sample["ramp_s"]**order
                assert sample[key]==pytest.approx(peak)
        for name,bounds in row["lower_mm"].items():
            assert len(bounds)==5 and min(bounds)>0
            if length==30:
                assert bounds==control["cases"][name]["piece_lower_mm"]


def test_fixed_duration_and_invalid_speed():
    assert peaks(60,500,.25)["jerk_mm_s3"]==peaks(30,250,.25)["jerk_mm_s3"]
    with pytest.raises(ValueError):
        peaks(30,0,.25)
