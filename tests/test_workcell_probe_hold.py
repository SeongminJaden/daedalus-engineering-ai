import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_probe_hold as hold


def test_step_sweeps_horizontal_then_vertical():
    seen = []
    def record(a,b):
        seen.append((a.tolist(),b.tolist()))
        return 2-len(seen)
    assert hold.held(record,np.array([0,3,5]),np.array([7,4,5])) == 0
    assert seen == [([0,3,5],[7,3,5]),([7,3,5],[7,4,5])]


def test_sampled_hold_limit():
    with pytest.raises(ValueError):
        hold.peak(np.array([500,650]),30,hold.scan.QUINTIC)


def test_every_held_interval():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-hold.json").read_text())
    for c,p in zip(data["cases"],(hold.scan.QUINTIC,hold.scan.SEPTIC),strict=True):
        nodes = hold.scan.NODES
        assert [r["omitted_tick"] for r in c["runs"]] == [None,*range(1,len(nodes)-1)]
        for i,r in enumerate(c["runs"]):
            x = np.delete(nodes,i) if i else nodes
            samples = np.linspace(x[:-1],x[1:],51)
            y = hold.scan.profile(samples,c["ramp_mm"],p)
            expected = np.abs(y-y[0]).max()
            assert hold.peak(x,c["ramp_mm"],p)["sup_mm"] == pytest.approx(expected)
            assert r["sup_mm"] == pytest.approx(expected)
            assert min(r["lower_mm"].values()) > .0399
            if i:
                assert expected > r["buffered_peak_mm"]
