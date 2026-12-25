import json
from pathlib import Path

import numpy as np
import pytest

from scripts.summarize_web_clearance_exposure import interval_exposure, summarize


def test_exposure_contains_analytic_linear_distance():
    for offset in (-2., 0., .3, 1., 3.):
        a, b = abs(offset), abs(2 - offset)
        lo, hi = interval_exposure(a, b, 2., .5)
        t = np.linspace(0, 1, 100001)
        actual = np.mean(np.abs(2*t-offset) <= .5)
        assert 0 <= lo <= actual + 2e-5
        assert actual <= hi + 2e-5 <= 1.00002
    assert interval_exposure(.1, .1, 0., .5) == (1., 1.)
    assert interval_exposure(1., 1., 0., .5) == (0., 0.)
    with pytest.raises(ValueError):
        interval_exposure(1., 3., .1, .5)


def test_archive_and_invalid_coverage():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-adaptive-clearance-v1.json"
    report = json.loads(path.read_text())
    result = summarize(report)
    assert len(result["pins"]) == 2
    assert 0 < result["guaranteed_pin_seconds"] < result["possible_pin_seconds"] <= 2
    report["intervals"].pop(0)
    with pytest.raises(ValueError, match="cover"):
        summarize(report)
