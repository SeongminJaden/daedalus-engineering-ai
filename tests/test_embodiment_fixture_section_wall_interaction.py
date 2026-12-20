from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_interaction as s


def archived(name,sha):
    return s.transfer.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)["cases"]


def test_sign_and_unavailable_interaction():
    case=archived("transfer",s.ZERO_SHA)[0]
    rows=[deepcopy(case) for _ in range(4)]
    for r,value in zip(rows,(10.,13.,9.,17.)):
        r["rigid_metrics"]["transfer_rms_m"]=value
    assert s.interaction(*rows)["effects"]["transfer_rms_m"]==dict(matched_half_minus_zero=3.,low_half_minus_zero=8.,
                                                                  zero_low_minus_matched=-1.,half_low_minus_matched=4.,interaction=5.)
    rows[-1].update(complete=False,joint_pass=False)
    assert not s.interaction(*rows)["effects"] and not s.interaction(*rows)["all_four_joint_pass"]
    rows[-1]["prefit_prefix_sha256"]="altered"
    with pytest.raises(ValueError,match="trajectories"):
        s.interaction(*rows)


def test_archive_independent_interaction_order_and_paired_history():
    d=json.loads((s.transfer.ref.ROOT/"embodiment-fixture-section-wall-interaction-v1.json").read_bytes())
    assert d["common_prefit_history_and_fit_verified"]
    for m,h,l,new,c in zip(archived("transfer",s.ZERO_SHA),archived("phase",s.PHASE_SHA),
                           archived("reading",s.LOW_SHA),d["cases"],d["comparisons"],strict=True):
        assert c==s.interaction(m,h,l,new)
        assert c["low_phase_control"]["common_raw_fit_history_and_timing_verified"]
        for e in c["effects"].values():
            assert e["interaction"]==pytest.approx(e["half_low_minus_matched"]-e["zero_low_minus_matched"])
