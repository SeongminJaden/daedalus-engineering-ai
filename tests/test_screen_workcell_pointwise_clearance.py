import copy
import math

import pytest

from scripts.screen_workcell_pointwise_clearance import exceedance_fraction, pointwise, screen
from scripts.screen_workcell_clearance_change import interval_change


def row(a, b, travel, name="pin"):
    return dict(node=name, start_s=0., end_s=1., start_gap_mm=a, end_gap_mm=b,
                travel_mm=travel, lower_bound_mm=1.)


def test_reversed_timing_is_visible_despite_equal_minima():
    source, candidate = row(1., 3., 2.), row(3., 1., 2.)
    assert interval_change(source, candidate, .1)["status"] == "within_cap"
    result = pointwise(source, candidate, .1)
    assert result["status"] == "failed" and result["max_change_range_mm"][0] == 2.
    assert exceedance_fraction(source, candidate, 1.) == pytest.approx([.5, .5])


def test_uncertainty_and_invalid_motion():
    assert pointwise(row(2., 2., 2.), row(2., 2., 2.), .1)["status"] == "unresolved"
    with pytest.raises(ValueError, match="travel"):
        pointwise(row(1., 4., 1.), row(1., 1., 0.), 1.)
    with pytest.raises(ValueError):
        pointwise(row(1., 1., 0.), row(1., 1., 0.), math.nan)
    assert exceedance_fraction(row(2., 2., 2.), row(2., 2., 2.), .1) == pytest.approx([0., .95])
    assert exceedance_fraction(row(3., 3., 0.), row(1., 1., 0.), 2.) == [0., 0.]


def test_identity_requires_matching_bytes_and_intervals():
    rows = [row(2., 2., 2.)]
    report = dict(status="bounded", source_sha256="a", supplied_sha256="b",
                  source=dict(intervals=rows), supplied=dict(intervals=copy.deepcopy(rows)))
    assert screen(report, .1)["status"] == "unresolved"
    report["supplied_sha256"] = "a"
    assert screen(report, .1)["status"] == "within_cap"
    report["supplied"]["intervals"].clear()
    assert screen(report, .1)["status"] == "unresolved"
