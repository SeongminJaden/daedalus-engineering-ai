import json
from pathlib import Path

import numpy as np
import pytest

from scripts.bound_shutter_occlusion import interval, audit


def intersects(eye, end, low, high):
    enter, leave = 0., 1.
    for e, d, lo, hi in zip(eye, end-eye, low, high):
        if abs(d) < 1e-14:
            if e < lo or e > hi:
                return False
        else:
            a, b = sorted(((lo-e)/d, (hi-e)/d))
            enter, leave = max(enter, a), min(leave, b)
    return enter <= leave


def test_interval_matches_independent_static_slab_checks():
    rng = np.random.default_rng(41)
    for _ in range(120):
        eye, end, center, delta = rng.normal(size=(4, 3))
        extent = rng.uniform(.05, .8, 3)
        low, high = center-extent, center+extent
        span = interval(eye, end, low, high, delta)
        for t in np.linspace(0, 1, 41):
            expected = intersects(eye, end, low+t*delta, high+t*delta)
            actual = span is not None and span[0] <= t <= span[1]
            assert actual == expected


def test_registered_plateau_has_bounded_common_occlusion():
    r = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/shutter-ray-intervals-v1.json"
    recorded = json.loads(path.read_text())
    assert r["source_sha256"] == recorded["source_sha256"]
    assert r["target_rays"] == 25
    assert r["all_ray_blocked_interval_s"] == pytest.approx(recorded["all_ray_blocked_interval_s"])
    assert r["common_duration_s"] == pytest.approx(.03822388390377862)
    assert all(x["blocked_s"] for x in r["rays"])


def test_invalid_box_rejected():
    with pytest.raises(ValueError):
        interval([0]*3, [1]*3, [1]*3, [0]*3, [0]*3)
