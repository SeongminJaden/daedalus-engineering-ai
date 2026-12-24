import hashlib
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_detour_nominal_retarget as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-detour-nominal-retarget-v1.json")


def test_deterministic_targets_and_mapping():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="ffe4344869f7234cd301286870bb4a1f0dff2b78fab214e544ba995e800ad40f"
    r=json.loads(raw)
    prior=json.loads(study.parent.release.hold.residual.SOURCE_PATH.read_bytes())
    donor=prior["rows"][0]["reference_knots"]
    arm=study.parent.replay.ticks.parent.stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    seed=donor[0]
    for i,w in enumerate(r["ik"]):
        assert w["seed_q_rad"]==seed and prior["rows"][i]["frozen_policy_command"]["command_m"]==w["command_m"]
        ref=study.parent.replay.DYNAMICS.paired.source.panel.prior.retarget(arm,seed,w["command_m"],r["goals_m"][i])
        assert ref==w["solution"]
        seed=ref["q_rad"]
    assert r["first_reference"][0]==donor[0]
    for i,u in enumerate((3/16,.5),1):
        old,new=np.array(donor),np.array(r["first_reference"])
        np.testing.assert_allclose(new[i]-((1-u)*new[0]+u*new[-1]),old[i]-((1-u)*old[0]+u*old[-1]),atol=1e-14)


def test_carry_fk_and_exact_stock_witness():
    r=json.loads(ARCHIVE.read_bytes())
    stock=study.parent.replay.ticks.parent.stock
    arm=stock.build_arm()
    arm.link("base_column").genome.section.outer_height_m=.15
    for i,s in enumerate(r["stages"]):
        run=s["run"]
        last=run["trace"][-1]
        if i:
            prev=r["stages"][i-1]["run"]["trace"][-1]
            assert all(prev[k]==run["trace"][0][k] for k in ("q_rad","qd_rad_s"))
        goal=r["goals_m"][int(s["stage"]=="second")]
        assert math.dist(forward_kinematics(arm,last["q_rad"]).tool_position(),goal)==s["metrics"]["error_m"]
        assert all(len(t["pairs"])==10 for t in s["stock"])
    s=r["stages"][0]
    witness=max(s["stock"],key=lambda t:max(p["common_volume_mm3"] for p in t["pairs"]))
    q=s["run"]["trace"][witness["tick"]]["q_rad"]
    checks=stock.geometry.contacts(arm,q,stock.geometry.cad.require_kernel())
    assert [{k:v for k,v in p.items() if k!="adjacent"} for p in checks if not p["adjacent"]]==witness["pairs"]
    assert r["route_eligible"]==(r["status"]=="second_pass" and r["all_phase_beams_pass"] and r["all_executed_stock_clear"]
                                 and all(s["metrics"]["clips"]==0 for s in r["stages"]))
