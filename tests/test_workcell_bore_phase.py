import json

import numpy as np
import pytest

from scripts import workcell_bore_phase as model


def test_arc_orientation_and_wrap():
    poly = np.array([[.5,-2],[2,-2],[2,2],[.5,2]])
    for p in (poly,poly[::-1]):
        arcs = model.arcs(p)
        assert sum(b-a for a,b in arcs)==pytest.approx(2*np.pi/3)
        assert not model.gaps(arcs,3)
        assert sum(b-a for a,b in model.gaps(arcs,2))==pytest.approx(np.pi/3)
    assert model.arcs(np.zeros((3,2)))==[]
    assert model.arcs(poly+[1,0])==[]


def test_phase_projection_with_multiple_windows():
    period = np.pi
    intervals = [(period*.8,period*1.2),(period*.1,period*.6)]
    gap, = model.gaps(intervals,2)
    assert gap==pytest.approx((.6*period,.8*period))
    assert model.gaps([],2)==[(0.,period)]


def test_phase_coverage_respects_lattice():
    parent = model.prior.pixels.archive("workcell-bore-sampling-v1.json",model.PARENT)
    data = json.loads((model.prior.pixels.labels.ROOT/"workcell-bore-phase-v1.json").read_text())
    assert set(data["cases"])==set(parent["cases"]) and len(data["cases"])==36
    for site,layouts in data["cases"].items():
        assert layouts["512"]["covered"]
        for n,row in layouts.items():
            sampled = parent["cases"][site]["layouts"][n]
            if row["covered"]:
                assert sampled["passes"]==sampled["phases"] and row["uncovered_fraction"]==0
            else:
                assert 0 < row["uncovered_fraction"] <= 1
                assert 0 <= row["failing_phase_deg"] < 360/int(n)
                assert row["error_lower_mm"]>parent["target_mm"]
