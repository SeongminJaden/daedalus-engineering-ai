from copy import deepcopy
from hashlib import sha256
import json

import pytest

from projects.manipulator import embodiment_wall_profile_evidence_v2 as s


def inputs():
    ref=s.v1.ref
    parent=ref.frozen(s.upper.PARENT_FILE,s.upper.PARENT_SHA)
    primary=ref.frozen(s.PRIMARY_FILE,s.PRIMARY_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",parent["sources"]["embodiment-wall-lower-endpoint-v1.json"])
    return parent,primary,control


def test_upper_models_and_frozen_encoder_origin(monkeypatch):
    monkeypatch.setattr(s.upper.transfer.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    for cell in s.upper.CELLS:
        kw=s.upper.replay(cell,fractions=[1.])
        assert kw["wall_mm"]==5.98 and kw["task_id"]=="panel_rows-02" and kw["velocity_phase"]==cell[1]
        assert kw.get("indicated_mm",5.98)==(5.96 if cell[0]=="torque_only" else 5.98)
    with pytest.raises(ValueError):
        s.upper.replay(("matched",.5),fractions=[1.])


def test_two_rows_extended_in_place_with_verifiable_provenance():
    parent,primary,control=inputs()
    old=deepcopy(parent)
    d=s.extend(parent,primary,control)
    assert parent==old
    assert d==json.loads((s.v1.ref.ROOT/"embodiment-wall-profile-evidence-v2.json").read_bytes())
    assert sha256((s.v1.ref.ROOT/d["parent_file"]).read_bytes()).hexdigest()==d["parent_sha256"]
    assert len(d["records"])==len(old["records"])==24 and d["counts"]["unknown"]==10
    changed=[(a,b) for a,b in zip(old["records"],d["records"],strict=True) if a!=b]
    assert {(b["assignment"],b["velocity_phase"]) for _,b in changed}==set(s.upper.CELLS)
    for a,b in changed:
        assert a["status"]=="unknown" and b["station"]=="panel_rows-02" and b["wall_mm"]==5.98
        assert a.keys()==b.keys() and b["source_sha256"]==s.PRIMARY_SHA and b["evidence_role"]=="wall_transfer"
        trial=next(c["trial"] for c in primary["cases"] if c["assignment"]==b["assignment"])
        assert b["metrics"]==s.v1.midpoint.metrics(trial)


def test_incomplete_run_is_failure_and_replacement_is_rejected():
    parent,primary,control=inputs()
    c=primary["cases"][0]
    c["trial"].update(sample_count=5,joint_pass=False)
    c["verdict"]["all_pass"]=False
    result=s.extend(parent,primary,control)
    assert result["counts"]["fail"]>=1
    s.v1.query(parent,"panel_rows-02",5.98,c["assignment"],c["velocity_phase"])["status"]="fail"
    with pytest.raises(ValueError,match="replace"):
        s.extend(parent,primary,control)
