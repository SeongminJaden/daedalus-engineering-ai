import json
import numpy as np
import pytest

from scripts import workcell_bore_sampling as model


def test_interleaved_angles_and_empty_phase():
    y = np.array([1.2,np.inf,1.03,np.inf,1.04,np.inf,1.06,np.inf])
    r = model.phase_test(y,2,[1.,1.00001])
    assert r == dict(phases=4,passes=2,misses=2,worst_phase_index=1,worst_upper_mm=None)
    with pytest.raises(ValueError):
        model.phase_test(y,3,[1.,1.00001])
    with pytest.raises(ValueError):
        model.phase_test(y,2,[1.1,1.2])


def test_nested_layouts_and_threshold():
    data = json.loads((model.prior.pixels.labels.ROOT/"workcell-bore-sampling-v1.json").read_text())
    assert len(data["cases"])==36
    assert data["parent_sha256"]==model.PARENT
    for case in data["cases"].values():
        previous = np.inf
        for n in model.COUNTS:
            r = case["layouts"][str(n)]
            assert r["phases"]*n==4096 and r["misses"]==0
            assert r["worst_upper_mm"]<=previous
            previous = r["worst_upper_mm"]
            assert (previous<=.05)==(r["passes"]==r["phases"])
    assert data["summary"]["256"]["all_phases_pass"]==35
    assert data["summary"]["512"]["all_phases_pass"]==36
