import json
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from scripts.summarize_web_clearance_exposure import compare, interval_exposure, summarize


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


def test_comparison_identity_and_screen_binding():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-adaptive-clearance-v1.json"
    source = json.loads(path.read_text())
    pair = dict(schema="daedalus.web_adaptive_clearance_comparison.v1", status="measured",
                source_sha256=source["source_sha256"], supplied_sha256=source["source_sha256"],
                source=source, supplied=deepcopy(source))
    assert compare(pair)["delta_upper_pin_seconds"] == 0
    pair["supplied_sha256"] = pair["supplied"]["supplied_sha256"] = "a" * 64
    change = compare(pair)
    assert change["delta_lower_pin_seconds"] < 0 < change["delta_upper_pin_seconds"]
    pair["supplied"]["threshold_mm"] = 1.
    with pytest.raises(ValueError, match="mismatch"):
        compare(pair)
