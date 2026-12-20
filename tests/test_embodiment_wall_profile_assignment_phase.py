from copy import deepcopy
import json

import pytest

from projects.manipulator import embodiment_wall_profile_assignment_phase as s


def test_half_phase_model_assignments(monkeypatch):
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    for name in s.NAMES:
        opts=s.replay(name,fractions=[.4,.6,.9,1.])
        assert opts["velocity_phase"]==.5 and opts["wall_mm"]==5.94
        assert opts.get("torque_matches_physical",False)==(name=="torque_only")
        assert opts.get("indicated_mm",5.94)==(5.92 if name=="torque_only" else 5.94)


def test_changed_prefix_rejected_and_incomplete_retained():
    ref=s.bias.prior.ref
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA)
    transfer=ref.frozen("embodiment-wall-profile-assignment-transfer-v1.json",s.TRANSFER_SHA)
    old=transfer["cases"][1]["new_torque_trial"]
    trial=deepcopy(old)
    trial["prefix_sha256"]="different"
    cell=transfer["cases"][1]["station02"]["torque_only"]
    with pytest.raises(ValueError,match="pre-fit"):
        s.compare("torque_only",trial,old,cell,control)
    trial.update(prefix_count=9,sample_count=9,joint_pass=False)
    trial["rigid"]["completed"]=False
    result=s.compare("torque_only",trial,old,cell,control)
    assert result["half_minus_zero"]["prefix_matches"] is None
    assert result["half"]["failure_reasons"]==["incomplete_replay"]


def test_archive_joins_frozen_profile_and_assignments():
    ref=s.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-assignment-phase-v1.json").read_bytes())
    old=ref.frozen("embodiment-wall-profile-assignment-transfer-v1.json",s.TRANSFER_SHA)["cases"][1]
    assert d["fractions"]==old["fractions"] and d["velocity_phase"]==.5
    assert len(d["cases"])==2
    for c in d["cases"]:
        assert c["zero"]==old["station01"][c["assignment"]]
        assert c["half_minus_zero"]["prefix_matches"] and c["half_trial"]["sample_count"]==768
        assert c["half_minus_zero"]["effective_margin_change_nm_rad"]==c["half"]["effective_margin_nm_rad"]-c["zero"]["effective_margin_nm_rad"]
