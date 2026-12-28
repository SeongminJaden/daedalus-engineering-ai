"""Continue the 33-count calibrated spring index from its archived first knot."""
import json
import math
from types import SimpleNamespace

from . import embodiment_annular_spring_tare as tare
from . import embodiment_annular_arbor_dataset as dataset

SOURCE = ("embodiment-annular-spring-tare-v1.json",
          "9792042d39fd035b0c1f0566619f5defd54b2f60df80b7e6bb33a32963bb79ff")
previous = tare.bias_study.previous
io, arc = previous.io, previous.arc


def donor(doc):
    candidates=[(build["factors"],e) for build in doc["cases"] for e in build["executions"]]
    if len(candidates)!=4 or any(not e["physical_pass"] or not e["segment_rms_pass"] for _,e in candidates):
        raise ValueError("Incomplete first-segment cohort")
    f,e=max(candidates,key=lambda item:item[1]["endpoint_error_m"])
    if (f!=[1.05,.95] or e["counts"]!=33 or e["run"] is None or e["origin"]!="new_count_replay"
            or e["trace_sha256"]!=e["run"]["trace_sha256"]):
        raise ValueError("Different registered continuation")
    return f,e


def continue_index(first, original, start, move, measure, caps, mass, arc_cap):
    rows=[]
    state=start
    for i,seg in enumerate(original):
        row=dict(knot=i+1,goal_m=seg["goal_m"],source_reference_sha256=seg["run"]["source_reference_sha256"],
                 status="blocked_predecessor",run=None,checks=None)
        rows.append(row)
        if state is None:
            continue
        target=seg["run"]["trace"][-1]["reference_q_rad"]
        if not seg["endpoint"]["eligible"] or not all(seg["endpoint"]["checks"].values()):
            raise ValueError("Different static endpoint")
        run=first if i==0 else move(state,target,seg["goal_m"])
        gates,end=arc.advance(run,state,target,caps,mass)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=row["source_reference_sha256"]:
            raise ValueError("Changed reference trajectory")
        path=measure([run])
        arc_pass=path["max_arc_distance_m"]<=arc_cap
        state=end if arc_pass else None
        row.update(run=run,checks=gates,sampled_arc_pass=arc_pass,max_sampled_arc_m=path["max_arc_distance_m"],
                   status="passed" if state is not None else "failed")
    return rows,state


def report(root=io.ROOT):
    refs=(SOURCE,tare.SOURCE,previous.returning.ARC,dataset.SOURCE)
    saved,bias,ring,choice=[io.read(root,*r) for r in refs]
    p=bias["plan"]
    if (io.digest(p)!=saved["prior_plan_sha256"] or any(saved["sources"][n]!=h for n,h in refs[1:3])
            or choice["sources"][refs[2][0]]!=refs[2][1]):
        raise ValueError("Incompatible tare or references")
    factors,case=donor(saved)
    reg=ring["plan"]
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    original=ring["cases"]["145.462_mm"]
    plan_design=p["design"]
    if (geo.properties(arm)["design_sha256"]!=plan_design["arm_sha256"] or prep["limits"]!=p["limits"]
            or io.digest(original["start"])!=p["start_sha256"] or p["caps"]!=reg["caps"]):
        raise ValueError("Different start, design or gates")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=previous.Spring(*p["nominal_spring"],*factors)
    controller=tare.bias_study.calibration.Controller(case["counts"],p["nominal_spring"][1])
    hook=SimpleNamespace(nominal=controller.compensate,actual=plant.actual)
    def move(state,target,goal):
        return enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,16,
                plan_design["inertia_kg_m2"],prep,mass=p["payload_kg"],shoulder_spring=hook)
    def measure(runs):
        return arc.measured(arm,runs,reg["center_m"],reg["radius_m"],reg["start_rad"],reg["sweep_rad"])
    arc_cap=choice["decisions"]["arc_path"]["annular_caps"]["arc_m"]
    rows,end=continue_index(case["run"],original["segments"],original["start"],move,measure,p["caps"],plan_design["mass_kg"],arc_cap)
    runs=[r["run"] for r in rows if r["run"]]
    cmds=[x["command"]["applied_nm"] for run in runs for x in run["trace"] if x["command"]]
    rms=[math.sqrt(math.fsum(t*t for t in axis)/len(cmds)) for axis in zip(*cmds)]
    path=measure(runs)
    return dict(schema="daedalus.annular-tare-index.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                first_trace_sha256=case["trace_sha256"],design=plan_design,factors=factors,counts=case["counts"],
                nominal_spring=p["nominal_spring"],start_sha256=p["start_sha256"],arc_cap_m=arc_cap,
                shoulder_rms_cap_nm=p["segment_rms_cap_nm"],segments=rows,terminal=end,complete=end is not None,
                sampled_path=path,observed_ticks=len(cmds),observed_rms_nm=rms,
                complete_index_rms_pass=rms[1]<=p["segment_rms_cap_nm"] if end is not None else None,
                final_endpoint_error_m=runs[-1]["trace"][-1]["error_m"] if end is not None else None,
                scope="One previously observed calibration count with largest first-knot endpoint error. "
                      "Archived first segment reused once, achieved q/v/reference carried at every knot. "
                      "Stop after first failed movement or sampled arc gate. No repeat cycle, continuous-path, "
                      "six-second duty, physical sensor or hardware evidence.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
