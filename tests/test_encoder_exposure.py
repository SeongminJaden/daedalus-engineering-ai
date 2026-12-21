import json

import numpy as np
import pytest

from scripts.encoder_exposure import ROOT, SLOTS, PITCH_UM, integrated, continuous_count, phase_counts


def test_threshold_against_independent_time_quadrature():
    arcs = np.arange(SLOTS)[:,None]+[0.,.5]
    arcs[1,1] = 1+89/PITCH_UM
    beam,travel = 120,145
    visible,missing = integrated(arcs,beam,travel)
    assert not missing
    t = np.linspace(-.24,2.5,1201,endpoint=False)
    x = t[:,None]*PITCH_UM+np.linspace(-travel/2,travel/2,513)
    power = np.zeros_like(x)
    for lo,hi in np.vstack((arcs[-1]-SLOTS,arcs[:3]))*PITCH_UM:
        power += np.maximum(0,np.minimum(x+beam/2,hi)-np.maximum(x-beam/2,lo))/beam
    avg = ((power[:,1:]+power[:,:-1])/2).mean(axis=1)
    np.testing.assert_array_equal(np.searchsorted(visible.ravel(),t)%2,avg>=.5)
    assert phase_counts(visible,512,4)=={str(continuous_count(visible)):4}
    with pytest.raises(ValueError,match="Adjacent"):
        integrated(arcs,200,200)


def test_angular_order_and_loss_without_missing_pulses():
    arcs = np.arange(SLOTS)[:,None]+[-.02,.48]
    assert continuous_count(arcs)==4*SLOTS
    arcs[4,1] = 4.21
    assert continuous_count(arcs)==4*(SLOTS-1)
    data = json.loads((ROOT/"encoder-web-615-exposure.json").read_bytes())
    assert all(r["continuous_count"]==2048 for r in data["rows"] if r["scene"]=="source")
    case, = [r for r in data["rows"] if r["scene"]=="job_615" and r["rpm"]==4800 and r["beam_um"]==120]
    assert not case["missing_periods"] and case["continuous_count"]==2024
