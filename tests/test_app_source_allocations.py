import pytest

from scripts.screen_app_source_allocations import audit, review, source_row


def test_source_bound_overlap_control():
    a,b = audit()["rows"]
    assert a["modeled_status"] == "model_exceeds_budget"
    assert b["modeled_status"] == "model_within_budget"
    assert a["source_sha256"] == b["source_sha256"]
    assert not a["execution_authorized"]


def test_missing_source_and_underallocation():
    row = audit()["rows"][0]
    source = source_row(row["source_sha256"])
    record = dict(schema="daedalus.app_source_allocations.v1", source_sha256=source["sha256"],
                  copies=1, budget_mib=150, allocations=[
                      dict(allocation_id="geo",kind="geometry",copy=0,size_mib=0,
                           start_range_s=[0,0],end_range_s=[1,1])])
    with pytest.raises(ValueError, match="smaller"):
        review(record)
    record["allocations"][0]["size_mib"] = source["packed_geometry_bytes"]/1024**2
    with pytest.raises(ValueError, match="Missing"):
        review(record)
    with pytest.raises(ValueError, match="Unknown"):
        source_row("0"*64)
