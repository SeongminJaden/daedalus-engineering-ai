"""Single inward wall thickening on the verified 4 mm nominal Cartesian-retarget baseline."""
import json
from itertools import combinations
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.inertia import link_inertia
from . import embodiment_detour_nominal_retarget as earlier

SOURCE_SHA = "ffe4344869f7234cd301286870bb4a1f0dff2b78fab214e544ba995e800ad40f"
SOURCE_PATH = earlier.SOURCE_PATH.with_name("embodiment-detour-nominal-retarget-v1.json")


def audit():
    parent=earlier.parent
    replay=parent.replay
    source=replay.DYNAMICS.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),0.)
    arm.link("base_column").genome.section.outer_height_m=.15
    digest=replay.ticks.parent.digest
    if digest(arm.model_dump(mode="json"))!=source["design_sha256"] or arm.link("forearm").genome.section.wall_thickness_m!=.004:
        raise ValueError("Registered 4 mm control differs")
    def properties(a):
        link=a.link("forearm")
        return dict(design_sha256=digest(a.model_dump(mode="json")),section=link.genome.section.model_dump(mode="json"),
                    mass_kg=link.mass_kg(2700.),com_inertia_kg_m2=link_inertia(link,2700.).tolist())
    original=properties(arm)
    arm=arm.model_copy(deep=True)
    arm.link("forearm").genome.section.wall_thickness_m=.0045
    changed=properties(arm)
    cad=stock.geometry.cad
    kernel=cad.require_kernel()
    blanks={}
    for link in arm.links:
        sec=link.genome.section
        blanks[link.name]=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
    adjacent={frozenset((j.parent,j.child)) for j in arm.joints}
    first,second=source["first_reference"],source["second_reference"]
    goals=source["goals_m"]
    initial=source["stages"][0]["run"]["trace"][0]
    q,v=map(np.array,(initial["q_rad"],initial["qd_rad_s"]))
    stages=[]
    checks=None
    for stage in ("first","hold","second"):
        if stage=="first":
            run=replay.execute(arm,q,v,first,[16,24,40],goals[0])
        elif stage=="hold":
            run=parent.hold_run(arm,last,dict(reference_q_rad=first[-1],goal_m=goals[0]))
        else:
            run=replay.execute(arm,q,v,second,[20],goals[1])
        base=next(s for s in source["stages"] if s["stage"]==stage)
        if any(s["time_s"]!=b["time_s"] or s["reference_q_rad"]!=b["reference_q_rad"]
               for s,b in zip(run["trace"],base["run"]["trace"])):
            raise ValueError("Changed reference")
        beam=replay.SCHEDULE.parent.beam.evaluate(arm,run,source["protocol"]["stress_limit_pa"],source["protocol"]["displacement_limit_m"])
        poses=[]
        for i,s in enumerate(run["trace"]):
            frames=forward_kinematics(arm,s["q_rad"]).link_transforms
            bodies={n:cad._place(body,frames[n],kernel) for n,body in blanks.items()}
            pairs=[dict(pair=[a,b],**cad.measure(bodies[a],bodies[b])) for a,b in combinations(bodies,2)
                   if frozenset((a,b)) not in adjacent]
            poses.append(dict(tick=i,state_sha256=digest([changed["design_sha256"],s["q_rad"]]),pairs=pairs))
        stages.append(dict(stage=stage,run=run,metrics=parent.metrics(run,beam),stock=poses))
        if not run["completed"]:
            break
        last=run["trace"][-1]
        q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if stage=="hold":
            checks=parent.release.release_checks(dict(run=run,beam=beam,protocol=source["protocol"],hold_ticks=8,
                stock=[dict(hold_tick=p["tick"],pairs=p["pairs"]) for p in poses]))
            if not all(checks.values()):
                break
    all_clear=all(p["status"]=="positive_gap" for s in stages for t in s["stock"] for p in t["pairs"])
    beams_ok=all(s["metrics"]["checks"][k] is True for s in stages for k in ("stress_pa","displacement_m"))
    return dict(schema="daedalus.detour_nominal_thick_wall.v1",source_sha256=SOURCE_SHA,original=original,variant=changed,
                protocol=source["protocol"],policy_sha256=source["policy_sha256"],goals_m=goals,deadlines_s=source["deadlines_s"],
                reference_sha256=digest([first,second]),release_checks=checks,stages=stages,all_executed_stock_clear=all_clear,
                all_phase_beams_pass=beams_ok,original_route_eligible=source["route_eligible"],
                route_eligible=len(stages)==3 and stages[-1]["run"]["goal_pass"] is True and all_clear and beams_ok
                and all(s["run"]["completed"] and not s["run"]["clipped_commands"] for s in stages))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
