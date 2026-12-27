import json
from pathlib import Path

import numpy as np
import pytest

from scripts.screen_shutter_exposure_phase import phase_coverage, audit


def test_phase_fraction_against_explicit_frame_centers():
    start, end = .4617761160962214, .5
    for fps in (30, 60):
        r = phase_coverage(start, end, fps, .5)
        period, half = 1/fps, .25/fps
        phases = np.arange(10000) * period/10000
        observed = sum(any(start <= p+k*period-half and p+k*period+half <= end
                           for k in range(0, 35)) for p in phases)/len(phases)
        assert observed == pytest.approx(r["phase_fraction"], abs=.0002)
    assert not phase_coverage(start, end, 30, .5)["every_phase_covered"]
    assert phase_coverage(start, end, 60, .5)["every_phase_covered"]


def test_boundaries_and_invalid_inputs():
    assert phase_coverage(0, .001, 30, .5)["full_exposure_center_window_s"] is None
    for args in ((1, 0, 30, .5), (0, 1, 0, .5), (0, 1, 30, 0), (0, float("nan"), 30, .5)):
        with pytest.raises(ValueError):
            phase_coverage(*args)


def test_registered_report():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/shutter-exposure-phase-v1.json"
    assert audit() == json.loads(path.read_text())
