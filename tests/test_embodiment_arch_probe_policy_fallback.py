import json
import pytest
from projects.manipulator import embodiment_arch_probe_policy_fallback as model


def test_exact_abstentions_and_fallback_with_no_joint_motion(monkeypatch):
    def unexpected(*args,**kwargs):
        pytest.fail("No new policy inference expected")
    monkeypatch.setattr(model.prior.clone,"infer",unexpected)
    d=model.study()
    path=model.prior.clone.bc.ROOT/"embodiment-arch-probe-policy-fallback-v1.json"
    assert path.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert len(d["rows"])==2
    for r in d["rows"]:
        assert r["mode"]=="direct_ik" and r["policy_command"] is None
        assert r["accepted"] and r["within_loaded_goal_tolerance"]
        assert r["ik"]["iterations_used"]==r["joint_change_rad"]==0
        assert r["loaded_after_error_m"]==r["loaded_before_error_m"]


def test_gate_boundary_and_contradiction():
    response=dict(request_sha256="sample",command_target_xyz_m=[0,1,0])
    record=dict(hull_facet_violation_m=1e-12,domain_decision="permitted",gated_response=response,
                requery=dict(request_sha256="sample",goal_xyz=[1,0,0]))
    assert model.select(record,1e-12)==("frozen_policy",[0,1,0])
    record["hull_facet_violation_m"]+=1e-12
    with pytest.raises(ValueError,match="contradicts"):
        model.select(record,1e-12)
    record.update(domain_decision="abstain",gated_response=None)
    assert model.select(record,1e-12)==("direct_ik",[1,0,0])
