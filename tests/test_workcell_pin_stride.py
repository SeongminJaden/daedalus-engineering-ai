import json

import numpy as np
import pytest

from scripts import workcell_pin_stride as model


def test_all_phase_replay():
    data = json.loads((model.ROOT/"workcell-pin-stride-v1.json").read_bytes())
    assert data==model.study()
    for case in data["cases"]:
        stride = case["stride"]
        phases = case["phases"]
        assert len(phases)==stride**2
        assert case["rays_per_site"]*len(phases)==(32-2*case["trim"])*(48-2*case["trim"])
        if case["trim"]==8:
            assert not any(r["false_positive"] or r["source_misses"] or r["removal_false_alarms"] for r in phases)
            misses = [(r["row"],r["col"],r["false_negative"]) for r in phases if r["false_negative"]]
            assert misses==([(i,3,["pin-17-1"]) for i in (0,5,6,7)] if stride==8 else [])


def test_reject_unequal_sample_counts():
    with pytest.raises(ValueError):
        model.sweep(np.zeros((3,1,32,48)),np.array([True]),np.array(["pin"]),1.,0,3)
