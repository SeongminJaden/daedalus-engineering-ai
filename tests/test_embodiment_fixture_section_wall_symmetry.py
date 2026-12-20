from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_symmetry as s


def archived(name,sha):
    return s.transfer.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)["cases"]


def test_symmetry_and_failed_endpoint():
    r=archived("transfer",s.ZERO_SHA)[0]
    m,l,h=(deepcopy(r) for _ in range(3))
    for case,value in zip((m,l,h),(3.,2.,4.)):
        case["rigid_metrics"]["transfer_rms_m"]=value
    assert s.symmetry(m,l,h)["metrics"]["transfer_rms_m"]["signed_midpoint_shift"]==0.
    h["rigid_metrics"]["transfer_rms_m"]=5.
    assert s.symmetry(m,l,h)["metrics"]["transfer_rms_m"]["signed_midpoint_shift"]==.5
    h.update(complete=False,joint_pass=False)
    result=s.symmetry(m,l,h)
    assert not result["high_pass"] and not result["metrics"]
    h["nominal_nm_rad"]+=1
    with pytest.raises(ValueError,match="support"):
        s.symmetry(m,l,h)


def test_archive_three_reading_comparison():
    d=json.loads((s.transfer.ref.ROOT/"embodiment-fixture-section-wall-symmetry-v1.json").read_bytes())
    assert d["common_prefit_history_and_fit_verified"] and (d["actual_mm"],d["indicated_mm"])==(6.1,6.12)
    for m,l,h,c in zip(archived("transfer",s.ZERO_SHA),archived("reading",s.LOW_SHA),d["cases"],d["comparisons"],strict=True):
        assert s.symmetry(m,l,h)==c
        assert c["same_fit_timing_verified"] and not c["same_high_and_matched_raw_history"]
        assert h["reserve_pass"]==(h["nominal_upper_pass"] and h["effective_margin_nm_rad"]>=d["required_margin_nm_rad"])
