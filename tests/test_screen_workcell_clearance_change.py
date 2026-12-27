import copy
import pytest

from scripts.screen_workcell_clearance_change import interval_change, screen, compare
from scripts.bound_web_workcell_static_sweep import bound
from scripts.prepare_complex_workcell_motion import build


def interval(lo, hi):
    return dict(lower_bound_mm=lo, start_gap_mm=hi, end_gap_mm=hi)


def test_interval_bounds_distinguish_failure_pass_and_uncertainty():
    assert interval_change(interval(3, 4), interval(0, 1), 1)["status"] == "failed"
    assert interval_change(interval(3, 3.01), interval(3, 3.01), .02)["status"] == "within_cap"
    assert interval_change(interval(0, 4), interval(0, 4), .1)["status"] == "unresolved"
    with pytest.raises(ValueError):
        interval_change(interval(2, 1), interval(0, 1), .1)
    with pytest.raises(ValueError):
        interval_change(interval(0, 1), interval(0, 1), float("nan"))


def test_aligned_frozen_control_and_identity():
    source, frozen = build()
    same = screen(compare(source), .1)
    assert same["status"] == "within_cap" and len(same["intervals"]) == 8
    report = screen(compare(frozen), .1)
    assert report["status"] == "failed"
    assert sum(r["status"] == "failed" for r in report["intervals"]) == 2
    assert all(r["absolute_change_range_mm"][0] > 3.99
               for r in report["intervals"] if r["status"] == "failed")


def test_invalid_time_grid_and_mismatched_intervals():
    source, _ = build()
    assert bound(source, times_override=[0., 1.])["status"] == "unresolved"
    report = compare(source)
    bad = copy.deepcopy(report)
    bad["supplied"]["intervals"].pop()
    assert screen(bad, .1)["status"] == "unresolved"
