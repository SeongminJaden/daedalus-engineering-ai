"""Compare a single 512 Hz plant replay with the pinned 256 Hz, 48-tick vertical leg."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_placement_two_third_retiming as previous

SOURCE_SHA="cb4f14bec61680625db02e217657e6c3f6e8f51727de652caddc86d801bcd42d"
ARCHIVE=previous.ARCHIVE.with_name("embodiment-radial-vertical-stress-refinement-v1.json")
timing=previous.timing
loaded=timing.physics.loaded


def advance(arm,q,v,tau,hz):
    for i in range(hz//32):
        q,v=loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,tau,1/hz,plant_acceleration=loaded.solve)
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            return q,v,i+1
    return q,v,None


def audit():
    src=previous.source.paths.radial.previous.pinned(previous.ARCHIVE,SOURCE_SHA)
    coarse=src["run"]
    base=previous.source.paths
    arm=base.transfer.wall.section_arm(base.radial.bc._changed_forearm_length(base.radial.bc.build_arm(),-.02),(40,80,3.5))
    state=src["handoff"]
    samples=coarse["trace"]
    refs=[dict(time_s=r["time_s"],reference_q_rad=r["reference_q_rad"]) for r in samples]
    if (src["duration_ticks"]!=48 or src["plant_hz"]!=256 or src["control_hz"]!=32 or (src["kp"],src["kd"],src["payload_kg"])!=(36,12,loaded.MASS)
            or base.transfer.wall.properties(arm)["design_sha256"]!=src["design_sha256"] or len(samples)!=49
            or timing.digest(samples)!=coarse["trace_sha256"] or timing.digest(refs)!=coarse["references_sha256"]
            or any(samples[0][k]!=v for k,v in state.items()) or [k for k,v in coarse["checks"].items() if not v]!=["stress_pa"]):
        raise ValueError("Invalid 256 Hz baseline, handoff or clock")
    q,v=np.array(state["q_rad"]),np.array(state["qd_rad_s"])
    knots=[state["reference_q_rad"],src["end_q_rad"]]
    beam=loaded.replay.SCHEDULE.parent.beam.beam
    props=beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    previous_tau=None
    load_samples=[]
    trace=[]
    stop=None
    for tick in range(49):
        ref,speed,acc=loaded.reference(knots,[48],tick)
        if ref.tolist()!=refs[tick]["reference_q_rad"] or refs[tick]["time_s"]!=tick/32:
            raise ValueError("Changed analytic reference")
        row=dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                 task_error_m=math.dist(forward_kinematics(arm,q).tool_position(),src["request"]["goal_xyz"]),command=None)
        trace.append(row)
        applied=None
        if tick<48:
            requested=loaded.payload.torque(arm,q,v,acc+36*(ref-q)+12*(speed-v),loaded.MASS)
            if not np.isfinite(requested).all():
                raise ValueError("Nonfinite torque")
            applied=np.clip(requested,-4.,4.)
            row["command"]=dict(requested_nm=requested.tolist(),applied_nm=applied.tolist(),
                                clipped_joints=np.flatnonzero(applied!=requested).tolist())
        for side,tau in (("left",previous_tau),("right",applied)):
            if tau is not None:
                acceleration=loaded.solve(arm,q,v,tau,2700.)
                result=beam.response(arm,props,(q,v,acceleration),loaded.MASS,tau,elbow)
                load_samples.append(dict(tick=tick,side=side,stress_pa=result["peak_stress_pa"],
                                         displacement_m=result["tip_displacement_m"],projection_error_nm=result["elbow_projection_error_nm"]))
        if applied is None:
            break
        q,v,sub=advance(arm,q,v,applied,512)
        if sub is not None:
            stop=dict(tick=tick,substep=sub)
            break
        previous_tau=applied
    peaks={k:max(load_samples,key=lambda s:s[k]) for k in ("stress_pa","displacement_m")}
    measure=timing.physics.schedule.stock_evaluator(arm)
    stock=[measure(row) for row in trace]
    checks=dict(completed=trace[-1]["tick"]==48 and stop is None,travel=stop is None,
                unclipped=all(not r["command"]["clipped_joints"] for r in trace if r["command"]),
                tracking=trace[-1]["task_error_m"]<=src["limits"]["goal_limit_m"] and stop is None,
                stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stock),
                stress_pa=peaks["stress_pa"]["stress_pa"]<=src["limits"]["stress_limit_pa"],
                displacement_m=peaks["displacement_m"]["displacement_m"]<=src["limits"]["displacement_limit_m"])
    old=coarse["metrics"]["peaks"]["stress_pa"]["stress_pa"]
    new=peaks["stress_pa"]["stress_pa"]
    return dict(schema="daedalus.radial_vertical_stress_refinement.v1",sources={previous.ARCHIVE.name:SOURCE_SHA},
                **{k:src[k] for k in ("task","design_sha256","model_sha256","handoff","request","decision","limits","duration_ticks",
                                     "deadline_s","control_hz","kp","kd","payload_kg","end_q_rad","second_trace_sha256")},
                coarse_hz=256,fine_hz=512,reference_sha256=coarse["references_sha256"],
                coarse=dict(trace_sha256=coarse["trace_sha256"],metrics=coarse["metrics"],checks=coarse["checks"],min_gap_mm=coarse["min_gap_mm"]),
                fine=dict(trace=trace,trace_sha256=timing.digest(trace),load_samples=load_samples,peaks=peaks,checks=checks,stop=stop,
                          min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),stock_sha256=timing.digest(stock),
                          passes=all(checks.values())),stress_change_pa=new-old,stress_excess_pa={"256":old-src["limits"]["stress_limit_pa"],
                          "512":new-src["limits"]["stress_limit_pa"]},successor_runs=[],scope="Two finite plant rates; identical controller and beam sample clocks")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
