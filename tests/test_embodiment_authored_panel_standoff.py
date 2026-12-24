import hashlib
import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_authored_panel_standoff as sim


def test_target_rule_has_no_model_or_training_dependency(monkeypatch):
    monkeypatch.setattr(sim.prior,"build_arm",lambda: pytest.fail("Geometry consulted"))
    monkeypatch.setattr(sim.gate.adapter,"contract",lambda: pytest.fail("Policy consulted"))
    sites=sim.stations()
    assert {tuple(round(x,12) for x in s["goal_m"]) for s in sites}=={(.5,y,z) for y in (.135,.165) for z in (-.02,.02)}
    assert all(s["standoff_m"]==[.495,*s["goal_m"][1:]] for s in sites)


def test_source_pairing_actual_standoff_and_no_extrapolation(monkeypatch):
    monkeypatch.setattr(sim.gate.adapter,"infer",lambda *args: pytest.fail("Outside-hull inference"))
    report=sim.study()
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="619e4e5cbfb7dffa1bb514c7d3d5ee0d33aabef0f6aa74582269a5d60a0aebbc"
    pairs=set()
    for c,delta in zip(report["cases"],(-.02,0.,.02),strict=True):
        arm=sim.prior._changed_forearm_length(sim.prior.build_arm(),delta)
        for r in c["rows"]:
            pairs.add(r["pair_id"])
            prepared=r["after_standoff"]
            assert prepared["seed_q_rad"]==r["standoff_ik"]["q_rad"]
            assert prepared["tool_m"]==forward_kinematics(arm,prepared["seed_q_rad"]).tool_position().tolist()
            for mode in ("direct","after_standoff"):
                result=r[mode]
                assert result["clone"] is None and result["decision"]["clone_response"] is None
                assert result["request"]["goal_xyz"]==r["goal_m"]
                xyz=forward_kinematics(arm,result["teacher"]["q_rad"]).tool_position()
                assert math.dist(xyz,r["goal_m"])<.001
    assert len(pairs)==4


def test_unreachable_standoff_prevents_second_call(monkeypatch):
    original=sim.prior.retarget
    def fail_prep(arm,seed,command,goal):
        if goal[0]==.495:
            return dict(status="outside_command_reach_bound",q_rad=None)
        return original(arm,seed,command,goal)
    monkeypatch.setattr(sim.prior,"retarget",fail_prep)
    for c in sim.study()["cases"]:
        assert c["summary"]["after_standoff"]["blocked_before_request"]==4
        assert c["summary"]["after_standoff"]["abstained"]==0
        assert all(r["after_standoff"] is None for r in c["rows"])
