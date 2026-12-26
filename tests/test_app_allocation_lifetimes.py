import pytest

from scripts.screen_app_allocation_lifetimes import audit, peak, review, screen


def test_half_open_and_uncertain_overlap():
    assert peak([(0, 1, 5), (1, 2, 7)])[0] == 7
    a, b = audit()["rows"]
    assert a["guaranteed_overlap_peak_mib"] == 896
    assert a["possible_overlap_peak_mib"] == 1152
    assert b["possible_overlap_peak_mib"] == 896
    assert a["modeled_status"] == "uncertain_overlap"
    assert b["modeled_status"] == "model_within_budget"
    assert not b["execution_authorized"]


def test_reject_duplicate_physical_allocations():
    row = dict(allocation_id="shared", size_mib=1, start_range_s=[0, 0], end_range_s=[1, 1])
    with pytest.raises(ValueError):
        review([row, row])
    assert screen([row], .5)["modeled_status"] == "model_exceeds_budget"
