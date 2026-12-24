"""Retarget two saved Cartesian commands once and transfer donor joint-space shaping."""
import json
from itertools import combinations
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_morphology_transfer as parent

SOURCE_SHA = "2cef00a0274aabfbd2eed1efd2d3b741db21fc203ab4a67bf2a6554456bb35d6"
SOURCE_PATH = parent.archive.SOURCE_PATH.with_name("embodiment-detour-morphology-transfer-v1.json")


def map_knots(donor, endpoint):
    a,b=map(np.array,(donor[0],donor[-1]))
    mapped=[donor[0]]
    offsets=[]
    for u,q in zip((3/16,.5),donor[1:-1],strict=True):
        offset=np.array(q)-(a+u*(b-a))
        offsets.append(offset.tolist())
        mapped.append((a+u*(np.array(endpoint)-a)+offset).tolist())
    return mapped+[endpoint],offsets


def audit():
    replay=parent.replay
    pinned=replay.DYNAMICS.paired.bundle.pinned
    control=pinned(SOURCE_PATH,SOURCE_SHA)
    source=pinned(parent.release.hold.residual.SOURCE_PATH,parent.release.hold.residual.SOURCE_SHA)
    first,second=source["rows"]
    donor=first["reference_knots"]
    q,v=map(np.array,(first["run"]["trace"][0]["q_rad"],first["run"]["trace"][0]["qd_rad_s"]))
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),0.)
    arm.link("base_column").genome.section.outer_height_m=.15
    design=replay.ticks.parent.digest(arm.model_dump(mode="json"))
    if design!=control["design_sha256"]["nominal"] or control["first_sha256"]!=parent.release.hold.residual.SOURCE_SHA:
        raise ValueError("Wrong nominal plant or reference")
    result=dict(schema="daedalus.detour_nominal_retarget.v1",source_sha256=SOURCE_SHA,first_sha256=control["first_sha256"],
                design_sha256=design,policy_sha256=control["donor_policy_sha256"],goals_m=control["goals_m"],
                protocol=control["protocol"],deadlines_s=control["deadlines_s"],ik=[],stages=[],release_checks=None,
                all_executed_stock_clear=None,all_phase_beams_pass=None,route_eligible=False,status="unassessed")
    seed=q.tolist()
    for ref in (first,second):
        command=ref["frozen_policy_command"]["command_m"]
        ik=replay.DYNAMICS.paired.source.panel.prior.retarget(arm,seed,command,ref["goal_m"])
        result["ik"].append(dict(seed_q_rad=seed,command_m=command,solution=ik))
        if ik["status"]!="converged" or not ik["within_limits"]:
            result["status"]="ik_unavailable"
            return result
        seed=ik["q_rad"]
    path,offsets=map_knots(donor,result["ik"][0]["solution"]["q_rad"])
    follow=[path[-1],result["ik"][1]["solution"]["q_rad"]]
    result.update(first_reference=path,second_reference=follow,shaping_offsets_rad=offsets)
    if not all(arm.within_limits(k,tol=0.) for k in path+follow):
        result["status"]="reference_outside_travel"
        return result
    cad=stock.geometry.cad
    kernel=cad.require_kernel()
    blanks={}
    for link in arm.links:
        sec=link.genome.section
        blanks[link.name]=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
    adjacent={frozenset((j.parent,j.child)) for j in arm.joints}
    for stage in ("first","hold","second"):
        if stage=="first":
            run=replay.execute(arm,q,v,path,first["periods"],first["goal_m"])
        elif stage=="hold":
            run=parent.hold_run(arm,last,dict(reference_q_rad=path[-1],goal_m=first["goal_m"]))
        else:
            run=replay.execute(arm,q,v,follow,[20],second["goal_m"])
        beam=replay.SCHEDULE.parent.beam.evaluate(arm,run,1e5,.5e-6)
        poses=[]
        for i,s in enumerate(run["trace"]):
            frames=forward_kinematics(arm,s["q_rad"]).link_transforms
            bodies={n:cad._place(b,frames[n],kernel) for n,b in blanks.items()}
            pairs=[dict(pair=[a,b],**cad.measure(bodies[a],bodies[b])) for a,b in combinations(bodies,2)
                   if frozenset((a,b)) not in adjacent]
            poses.append(dict(tick=i,state_sha256=replay.ticks.parent.digest([design,s["q_rad"]]),pairs=pairs))
        result["stages"].append(dict(stage=stage,run=run,metrics=parent.metrics(run,beam),stock=poses))
        if not run["completed"]:
            result["status"]="plant_stopped"
            break
        last=run["trace"][-1]
        q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if stage=="hold":
            checks=parent.release.release_checks(dict(run=run,beam=beam,hold_ticks=8,protocol=control["protocol"],
                                                     stock=[dict(hold_tick=p["tick"],pairs=p["pairs"]) for p in poses]))
            result["release_checks"]=checks
            if not all(checks.values()):
                result["status"]="second_blocked_by_release_gate"
                break
        if stage=="second":
            result["status"]="second_"+beam["status"]
    result["all_executed_stock_clear"]=all(p["status"]=="positive_gap" for s in result["stages"] for t in s["stock"] for p in t["pairs"])
    result["all_phase_beams_pass"]=all(s["metrics"]["checks"][k] is True for s in result["stages"] for k in ("stress_pa","displacement_m"))
    result["route_eligible"]=(result["status"]=="second_pass" and result["all_executed_stock_clear"] and result["all_phase_beams_pass"]
                              and all(s["metrics"]["clips"]==0 for s in result["stages"]))
    return result


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
