"""Single 2.5-second first-leg trial of the fixed short-arm planner detour."""
import json
from itertools import combinations
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_detour_retime as parent

SOURCE_SHA = "87a2b1ec4f6519bb5a305aafa8df03aed48ee6c479fb30705c423009fe3694e1"
SOURCE_PATH = parent.SOURCE_PATH.with_name("embodiment-sequential-detour-retime-v1.json")
PERIODS = ((16,24,40),(20,))


def audit():
    replay=parent.prior
    pinned=replay.DYNAMICS.paired.bundle.pinned
    two=pinned(SOURCE_PATH,SOURCE_SHA)
    one=pinned(parent.SOURCE_PATH,parent.SOURCE_SHA)
    if two["source_sha256"]!=parent.SOURCE_SHA or one["identities"]!=two["identities"]:
        raise ValueError("Control identities differ")
    stock=replay.ticks.parent.stock
    digest=replay.ticks.parent.digest
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design=digest(arm.model_dump(mode="json"))
    if design!=one["identities"]["plant"]:
        raise ValueError("Plant mismatch")
    cad=stock.geometry.cad
    kernel=cad.require_kernel()
    blanks={}
    for link in arm.links:
        s=link.genome.section
        blanks[link.name]=cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
    adjacent={frozenset((j.parent,j.child)) for j in arm.joints}
    q=np.array(one["rows"][0]["reference_knots"][0])
    v=np.zeros(6)
    rows,poses=[],[]
    for i,(base,slow,periods) in enumerate(zip(one["rows"],two["rows"],PERIODS,strict=True)):
        if any(base[k]!=slow[k] for k in ("goal_m","reference_knots","frozen_policy_command","frozen_policy_request")):
            raise ValueError("Source commands differ")
        blocked=bool(rows) and rows[-1]["status"]!="pass"
        start=80*i
        row=dict(goal_m=base["goal_m"],reference_knots=base["reference_knots"],periods=periods,
                 frozen_policy_request=base["frozen_policy_request"],frozen_policy_command=base["frozen_policy_command"],
                 deadlines_s=[base["deadline_s"],slow["relaxed_deadline_s"],(start+sum(periods))/32],
                 status="blocked_by_prior_waypoint",run=None,beam=None)
        rows.append(row)
        if blocked:
            continue
        run=replay.execute(arm,q,v,base["reference_knots"],periods,base["goal_m"])
        beam=replay.SCHEDULE.parent.beam.evaluate(arm,run,1e5,.5e-6)
        row.update(run=run,beam={k:w for k,w in beam.items() if k!="samples"},
                   status=beam["status"] if run["completed"] else "stopped")
        for j,s in enumerate(run["trace"]):
            if i and j==0:
                continue
            frames=forward_kinematics(arm,s["q_rad"]).link_transforms
            solids={n:cad._place(body,frames[n],kernel) for n,body in blanks.items()}
            pairs=[dict(pair=[a,b],adjacent=False,**cad.measure(solids[a],solids[b]))
                   for a,b in combinations(solids,2) if frozenset((a,b)) not in adjacent]
            poses.append(dict(tick=start+j,time_s=(start+j)/32,state_id=digest([design,s["q_rad"]]),pairs=pairs))
        q,v=map(np.array,(run["trace"][-1]["q_rad"],run["trace"][-1]["qd_rad_s"]))
    trace=rows[0]["run"]["trace"]
    return dict(schema="daedalus.sequential_detour_quadruple.v1",source_sha256=SOURCE_SHA,
                original_sha256=parent.SOURCE_SHA,identities=one["identities"],original_protocol=one["protocol"],
                route=one["route"],optimizer_sha256=one["optimizer_sha256"],
                first_goal_clock_checks=[dict(time_s=t/32,error_m=trace[t]["task_error_m"] if t<len(trace) else None)
                                         for t in (20,40,80)],rows=rows,achieved_stock=poses)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
