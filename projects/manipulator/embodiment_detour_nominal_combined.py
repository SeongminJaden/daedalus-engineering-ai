"""One matched 4.5 mm wall and 1.25x retiming trial on the nominal retarget assembly."""
import json
from itertools import combinations
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_nominal_thick_wall as source

PERIODS = (20,30,50)
THICK_SHA = "863ef8024c7c2456568a6e7f5d3376ce95e843711269e3bb8de4ae2a1d39ba1f"
SLOW_SHA = "6986501127ffbefe1ec48dc5e3e5ec07d164d094767eeecdf40089cdb5232303"
THICK_PATH = source.SOURCE_PATH.with_name("embodiment-detour-nominal-thick-wall-v1.json")
SLOW_PATH = source.SOURCE_PATH.with_name("embodiment-detour-nominal-retime-v1.json")


def audit():
    parent=source.earlier.parent
    replay=parent.replay
    control=replay.DYNAMICS.paired.bundle.pinned(source.SOURCE_PATH,source.SOURCE_SHA)
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),0.)
    arm.link("base_column").genome.section.outer_height_m=.15
    digest=replay.ticks.parent.digest
    design=digest(arm.model_dump(mode="json"))
    if design!=control["design_sha256"] or arm.link("forearm").genome.section.wall_thickness_m!=.004:
        raise ValueError("Wrong nominal assembly")
    pinned=replay.DYNAMICS.paired.bundle.pinned
    thick=pinned(THICK_PATH,THICK_SHA)
    slow=pinned(SLOW_PATH,SLOW_SHA)
    ref_hash=digest([control["first_reference"],control["second_reference"]])
    for archived in (thick,slow):
        if (archived["reference_sha256"]!=ref_hash or archived["source_sha256"]!=source.SOURCE_SHA
            or archived["policy_sha256"]!=control["policy_sha256"] or archived["protocol"]!=control["protocol"]):
            raise ValueError("Unmatched policy, reference, protocol or parent")
    if thick["original"]["design_sha256"]!=design or slow["design_sha256"]!=design:
        raise ValueError("Different original assembly")
    arm.link("forearm").genome.section.wall_thickness_m=.0045
    design=digest(arm.model_dump(mode="json"))
    if design!=thick["variant"]["design_sha256"] or list(PERIODS)!=slow["periods"][0]:
        raise ValueError("Candidate geometry or timing mismatch")
    cad=stock.geometry.cad
    kernel=cad.require_kernel()
    blanks={}
    for link in arm.links:
        sec=link.genome.section
        blanks[link.name]=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,kernel,link_frame=True)
    adjacent={frozenset((j.parent,j.child)) for j in arm.joints}
    first,second=control["first_reference"],control["second_reference"]
    initial=control["stages"][0]["run"]["trace"][0]
    q,v=map(np.array,(initial["q_rad"],initial["qd_rad_s"]))
    goals=control["goals_m"]
    stages=[]
    checks=None
    for name,start in (("first",0),("hold",100),("second",108)):
        if name=="first":
            run=replay.execute(arm,q,v,first,PERIODS,goals[0])
        elif name=="hold":
            run=parent.hold_run(arm,last,dict(reference_q_rad=first[-1],goal_m=goals[0]))
        else:
            run=replay.execute(arm,q,v,second,[20],goals[1])
        paired_trace=next(s for s in slow["stages"] if s["stage"]==name)["run"]["trace"]
        if any(a["reference_q_rad"]!=b["reference_q_rad"] or a["time_s"]!=b["time_s"]
               for a,b in zip(run["trace"],paired_trace)):
            raise ValueError("Clock or reference drift")
        beam=replay.SCHEDULE.parent.beam.evaluate(arm,run,control["protocol"]["stress_limit_pa"],
                                                  control["protocol"]["displacement_limit_m"])
        poses=[]
        for i,s in enumerate(run["trace"]):
            frames=forward_kinematics(arm,s["q_rad"]).link_transforms
            bodies={n:cad._place(body,frames[n],kernel) for n,body in blanks.items()}
            pairs=[dict(pair=[a,b],**cad.measure(bodies[a],bodies[b])) for a,b in combinations(bodies,2)
                   if frozenset((a,b)) not in adjacent]
            poses.append(dict(tick=i,task_time_s=(start+i)/32,state_sha256=digest([design,s["q_rad"]]),pairs=pairs))
        stages.append(dict(stage=name,run=run,metrics=parent.metrics(run,beam),stock=poses))
        if not run["completed"]:
            break
        last=run["trace"][-1]
        q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if name=="hold":
            checks=parent.release.release_checks(dict(run=run,beam=beam,protocol=control["protocol"],hold_ticks=8,
                stock=[dict(hold_tick=p["tick"],pairs=p["pairs"]) for p in poses]))
            if not all(checks.values()):
                break
    clear=all(p["status"]=="positive_gap" for s in stages for t in s["stock"] for p in t["pairs"])
    beams=all(s["metrics"]["checks"][k] is True for s in stages for k in ("stress_pa","displacement_m"))
    eligible=(len(stages)==3 and stages[-1]["run"]["goal_pass"] is True and clear and beams
              and all(s["run"]["completed"] and not s["run"]["clipped_commands"] for s in stages))
    trace=stages[0]["run"]["trace"]
    return dict(schema="daedalus.detour_nominal_combined.v1",thick_sha256=THICK_SHA,slow_sha256=SLOW_SHA,
                variant=thick["variant"],
                controls=[dict(design_sha256=cid,deadlines_s=c["deadlines_s"],eligible=c["route_eligible"],
                               phase_metrics=[s["metrics"] for s in c["stages"]])
                          for cid,c in ((thick["variant"]["design_sha256"],thick),(slow["design_sha256"],slow))],source_sha256=source.SOURCE_SHA,design_sha256=design,
                reference_sha256=digest([first,second]),policy_sha256=control["policy_sha256"],protocol=control["protocol"],
                goals_m=goals,periods=[PERIODS,[8],[20]],old_deadlines_s=control["deadlines_s"],deadlines_s=[3.125,3.375,4.],
                old_first_clock_error_m=trace[80]["task_error_m"] if len(trace)>80 else None,
                original_metrics=[s["metrics"] for s in control["stages"]],original_eligible=control["route_eligible"],
                stages=stages,release_checks=checks,all_stock_clear=clear,all_phase_beams_pass=beams,route_eligible=eligible)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
