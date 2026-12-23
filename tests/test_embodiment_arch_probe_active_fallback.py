import json
import pytest
from projects.manipulator import embodiment_arch_probe_active_fallback as model


def test_real_abstention_nonzero_ik_and_no_policy_call(monkeypatch):
    def no_policy(*args,**kwargs):
        pytest.fail("Out-of-support request must never call the policy")
    monkeypatch.setattr(model.fallback.prior.clone,"infer",no_policy)
    d=model.study()
    path=model.fallback.prior.clone.bc.ROOT/"embodiment-arch-probe-active-fallback-v1.json"
    assert path.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert d["target_m"]==[.449,.186,.026] and d["policy_command"] is None and d["mode"]=="direct_ik"
    assert d["joint_change_norm_rad"]>0 and d["ik"]["iterations_used"]==2
    for metric in ("rigid_error_m","loaded_error_m"):
        assert d["after"][metric]<d["ik"]["position_tolerance_m"]<d["before"][metric]
    for state in (d["before"],d["after"]):
        assert state["within_joint_limits"] and min(state["illustrative_headroom_nm"])>0
        assert len(state["static_hold_nm"])==6


def test_contradictory_existing_policy_call_rejected(monkeypatch):
    fixed=model.fallback.prior.fidelity.search.prior.frontier.prior.support.grid.fixed
    load=fixed.load
    def altered(name,digest):
        doc=load(name,digest)
        if name=="embodiment-arch-probe-support-map-v1.json":
            case=next(c for c in doc["cases"] if c["forearm_change_m"]==0 and c["height_mm"]==171.5625)
            next(s for s in case["sites"] if s["name"]==model.SITE)["request"]={"unexpected": True}
        return doc
    monkeypatch.setattr(fixed,"load",altered)
    with pytest.raises(ValueError,match="abstention"):
        model.study()
