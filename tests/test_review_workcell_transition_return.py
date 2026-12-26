import hashlib

import pytest

from scripts.prepare_complex_workcell_motion import build
from scripts.review_workcell_transition_return import compare, compare_rows


def row(a,b):
    return dict(node="pin",obstacle="rail",directed_window_s=[.5,0.],
                status="bracketed_first_below",safe_prefix_end_s=a,witness_time_s=b)


def test_interval_arithmetic_and_missing_events():
    source=[row(.225,.224)]
    assert compare_rows(source,[row(.225,.224)])[0]["status"]=="within_tolerance"
    assert compare_rows(source,[row(.205,.204)])[0]["status"]=="earlier"
    assert compare_rows(source,[row(.245,.244)])[0]["status"]=="later"
    missing=[dict(source[0],status="already_below")]
    assert compare_rows(source,missing)[0]["status"]=="event_outside_window_or_missing"
    with pytest.raises(ValueError):
        compare_rows(source,source+source)
    with pytest.raises(ValueError):
        compare_rows(source,source,float("nan"))


def test_registered_controls_and_receipt_binding():
    source,frozen=build()
    same,static=compare(source),compare(frozen)
    assert all(r["status"]=="within_tolerance" for r in same["rows"])
    assert all(r["status"]=="event_outside_window_or_missing" for r in static["rows"])
    sha=lambda b:hashlib.sha256(b).hexdigest()
    receipt=dict(schema="daedalus.workcell_motion_receipt.v1",track="WEB",status="completed",
                 source_sha256=sha(source),output_sha256=sha(frozen),settings_sha256=sha(b"settings"),
                 run_id="synthetic",build="synthetic")
    assert compare(frozen,receipt)["track"]=="WEB"
    with pytest.raises(ValueError,match="mismatched"):
        compare(source,receipt)
