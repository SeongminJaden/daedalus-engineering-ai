"""Loaded-feedback decision check on frozen teacher and clone inspection references."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_payload_terms as plant
from . import embodiment_development_policy_motion_capacity as motion

SOURCE = ("embodiment-development-policy-motion-capacity-v1.json",
          "4d7ede58ff414312ac94f9b8d10ae5aab063fbfbdbcfe4c7430623f990bac966")
LOAD = 1.520
CLOCK = 20
LIMIT = 10.
GOAL_TOL = .001
budget = motion.static.budget


def deadlines(rows, ticks, goals):
    by_tick = {r["tick"]:r for r in rows}
    result = []
    for tick,goal in zip(ticks,goals,strict=True):
        observed = by_tick.get(tick)
        error = math.dist(observed["tool_m"],goal) if observed is not None else None
        result.append(dict(tick=tick,goal_m=goal,error_m=error,passes=None if error is None else error<=GOAL_TOL))
    return result


def command(request):
    applied = np.clip(request,-LIMIT,LIMIT)
    return dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                clipped_joints=(np.flatnonzero(applied!=request)+1).tolist())


def run(arm,knots,ticks,goals,hz,*,control_hz=CLOCK):
    if control_hz <= 0 or hz <= 0 or hz % control_hz:
        raise ValueError("Plant clock must be a positive multiple of controller cadence")
    q = knots[0].copy()
    v = np.zeros_like(q)
    rows, failure = [], None
    solve = partial(plant.acceleration,delta=0.,payload_kg=LOAD)
    for tick in range(ticks[-1]+1):
        seg = min(int(np.searchsorted(ticks[1:],tick,side="right")),len(knots)-2)
        width = ticks[seg+1]-ticks[seg]
        u = (tick-ticks[seg])/width
        qr,vr,ar = motion.quintic(knots[seg],knots[seg+1],u,width/control_hz)
        if tick==ticks[-1]:
            qr=knots[-1]
        xyz = forward_kinematics(arm,q).tool_position()
        reference = forward_kinematics(arm,qr).tool_position()
        row = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),tool_m=xyz.tolist(),
                   reference_error_m=float(np.linalg.norm(xyz-reference)),command=None)
        rows.append(row)
        if tick == ticks[-1]:
            break
        desired = ar + plant.fb.KP*(qr-q) + plant.fb.KD*(vr-v)
        tau = plant.torque(arm,q,v,desired,None,delta=0.,payload_kg=LOAD)
        row["command"] = command(tau)
        for sub in range(hz//control_hz):
            q,v = plant.fb.midpoint_step(arm,q,v,np.array(row["command"]["applied_nm"]),1/hz,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                failure = dict(tick=tick,substep=sub+1,q_rad=q.tolist() if np.isfinite(q).all() else None)
                break
        if failure:
            break
    sites = deadlines(rows,ticks,goals)
    cmds = [r for r in rows if r["command"]]
    clipped = [r["tick"] for r in cmds if r["command"]["clipped_joints"]]
    return dict(plant_hz=hz,rows=rows,deadlines=sites,failure=failure,completed=failure is None,
                task_passes=failure is None and all(s["passes"] is True for s in sites),
                peak_reference_error_m=max(r["reference_error_m"] for r in rows),
                peak_requested_nm=max(abs(t) for r in cmds for t in r["command"]["requested_nm"]),
                first_clipped_tick=clipped[0] if clipped else None,clipped_commands=len(clipped))


def evaluate(p,entry,ticks,goals):
    bc = budget.bc
    arm = bc._changed_forearm_length(bc.build_arm(),entry["forearm_change_m"])
    if bc._digest(arm.model_dump(mode="json")) != p["design_sha256"]:
        raise ValueError("Changed design")
    knots = [np.asarray(s["q_rad"]) for s in p["samples"] if s["index"]==0]+[np.asarray(p["samples"][-1]["q_rad"])]
    errors = []
    for s in p["samples"]:
        if s["index"] not in (0,20,40):
            continue
        seg = s["segment"]
        q,v,a = motion.quintic(knots[seg],knots[seg+1],s["index"]/40,(ticks[seg+1]-ticks[seg])/CLOCK)
        if not all(np.allclose(x,s[k],atol=1e-12,rtol=0) for x,k in zip((q,v,a),("q_rad","qd_rad_s","qdd_rad_s2"))):
            raise ValueError("Reference clock or state changed")
        tau = plant.torque(arm,q,v,a,None,delta=0.,payload_kg=LOAD)
        errors.append(float(max(abs(tau-(np.array(s["unloaded_nm"])+LOAD*np.array(s["unit_nm_per_kg"]))))))
    if max(errors)>1e-10:
        raise ValueError("Zero-error inverse demand differs from frozen evidence")
    trials = [run(arm,knots,ticks,goals,hz) for hz in (200,400)]
    coarse,fine = trials
    changes = [abs(x["error_m"]-y["error_m"]) if x["error_m"] is not None and y["error_m"] is not None else None
               for x,y in zip(coarse["deadlines"],fine["deadlines"],strict=True)]
    return {**{k:p[k] for k in ("design_sha256","policy","forearm_mass_kg","forearm_length_m")},
            "sampled_inverse_capacity_kg":p["fine"]["capacity_kg"],"inside_sampled_envelope":LOAD<=p["fine"]["capacity_kg"],
            "knots_sha256":bc._digest([q.tolist() for q in knots]),"max_feedforward_check_nm":max(errors),
            "absolute_deadline_change_m":changes,"runs":trials}


def study():
    parent = budget.load(*SOURCE)
    entries = budget.load(*budget.ENTRY)["cases"]
    demo,sha = budget.load_demo(budget.bc.ROOT/"embodiment-demo-development-v1.json","development")
    times = [s["t"] for s in demo["samples"]]
    if sha!=parent["demo_sha256"] or times!=parent["demo_times_s"] or any(abs(t*CLOCK-round(t*CLOCK))>1e-12 for t in times):
        raise ValueError("Changed demo or incompatible clock")
    ticks = [round(t*CLOCK) for t in times]
    chosen = [(p,c) for p in parent["results"] for c in entries if c["forearm_change_m"] in (-.02,.02)
              and p["design_sha256"]==c["rollout"][0]["design_sha256"]]
    if len(chosen)!=4:
        raise ValueError("Missing frozen design/policy pair")
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(evaluate,p,c,ticks,[s["xyz"] for s in demo["samples"]]) for p,c in chosen]
        cases = [job.result() for job in jobs]
    selections = []
    for hz in (200,400):
        for policy in ("teacher","clone"):
            feasible = [c for c in cases if c["policy"]==policy and any(r["plant_hz"]==hz and r["task_passes"] for r in c["runs"])]
            selections.append(dict(plant_hz=hz,policy=policy,lightest_passing_designs=[c["design_sha256"] for c in feasible
                                    if c["forearm_mass_kg"]==min(x["forearm_mass_kg"] for x in feasible)]))
    return dict(schema="daedalus.inspection_policy_loaded_replay.v1",source_sha256=SOURCE[1],demo_sha256=sha,
                teacher_sha256=parent["teacher_sha256"],checkpoint_sha256=parent["checkpoint_sha256"],
                trajectory_group_id=parent["trajectory_group_id"],split="development",payload_kg=LOAD,control_hz=CLOCK,
                kp=plant.fb.KP,kd=plant.fb.KD,limit_nm=LIMIT,goal_tolerance_m=GOAL_TOL,deadline_ticks=ticks,
                cases=cases,selection=selections,scope="Known TCP load in controller and rigid plant. Payload chosen from "
                "the earlier inverse-capacity result to test its decision boundary. Fixed policy-derived joint paths, "
                "quintic rest at the four sites, sampled-data feedback, no policy adaptation or new held-out evidence. "
                "Neither a continuous clearance/strength screen nor a hardware rating.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
