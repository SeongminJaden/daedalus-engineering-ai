import pytest

from scripts.preflight_app_complex_workcell import audit


def test_pinned_complex_workcell_payload_and_limits():
    d=audit()
    a,b=d["cases"]
    assert a["input_limits"]["triangles"]==167370
    assert b["input_limits"]["triangles"]==499146
    assert all(c["input_limits"]["below_reference_limits"] for c in (a,b))
    assert b["one_copy_bytes"]>a["one_copy_bytes"]
    for c in (a,b):
        assert c["two_independent_copies_bytes"]==2*c["one_copy_bytes"]
        assert c["one_copy_bytes"]==c["packed_accessor_bytes"]+c["rgba8_full_mip_bytes"]
    assert not d["host_verified"] and not d["spending_authorized"]
