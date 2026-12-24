"""Position-constrained gravity-demand search at the worst saved nominal-arm pose."""
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_detour_loaded_gravity as gravity
from . import embodiment_detour_posture as prior

SOURCE = gravity.SOURCE.with_name("embodiment-detour-loaded-gravity-v1.json")
SHA = "1bdfe34168a0e02d5b114a5e7f9b63b3119fd5813265b82dec114807e4269c31"
ARCHIVE = SOURCE.with_name("embodiment-nominal-loaded-posture-v1.json")


def ratios(values, limits):
    return {key:values[key]/limits[key] for key in gravity.KEYS}


def audit():
    loaded = gravity.loaded
    pin = loaded.replay.DYNAMICS.paired.bundle.pinned
    evidence = pin(SOURCE,SHA)
    trace = pin(gravity.SOURCE,gravity.SHA)
    arm = loaded.assembly()
    if (evidence["source_sha256"]!=gravity.SHA or evidence["payloads_kg"]!=[0.,.125] or
        loaded.digest(arm.model_dump(mode="json"))!=evidence["design_sha256"] or
        any(trace[k]!=evidence[k] for k in ("design_sha256","policy_sha256","reference_sha256","periods","tcp_offset_m"))):
        raise ValueError("Nominal load, original route or design mismatch")
    limits = evidence["limits"]
    ranking = [dict(tick=r["tick"],utilization=max(ratios(r["loaded"],limits).values()),pose_sha256=r["pose_sha256"])
               for r in evidence["rows"]]
    worst = max(ranking,key=lambda r:r["utilization"])
    row, = [r for r in evidence["rows"] if r["tick"]==worst["tick"]]
    phase,tick = row["source_rows"][0]
    stage, = [s for s in trace["stages"] if s["stage"]==phase]
    if row["q_rad"]!=stage["run"]["trace"][tick]["q_rad"] or worst["utilization"]<=1.:
        raise ValueError("Missing infeasible source witness")
    q = np.array(row["q_rad"])
    goal = forward_kinematics(arm,q).tool_position()
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    props = beam.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    measure = gravity.source.stock_evaluator(arm)

    def evaluate(x):
        static = gravity.static_at(arm,props,elbow,x,.125)
        usage = ratios(static,limits)
        return dict(**static,ratios=usage,objective=max(usage.values()))

    def witness(x):
        pairs = measure(dict(tick=0,q_rad=x.tolist()))["pairs"]
        return dict(q_rad=x.tolist(),tcp_error_m=float(np.linalg.norm(forward_kinematics(arm,x).tool_position()-goal)),
                    pairs=pairs,clear=all(p["status"]=="positive_gap" for p in pairs),**evaluate(x))

    original = current = witness(q)
    if abs(original["objective"]-worst["utilization"])>1e-12:
        raise ValueError("Stationary demand differs from source")
    trials = []
    reason = "iteration_budget"
    for iteration in range(1,prior.ITERATIONS+1):
        jacobian = position_jacobian(arm,q)
        if np.linalg.matrix_rank(jacobian)<3:
            reason = "rank_deficient"
            break
        h = 1e-5
        gradient = np.array([(evaluate(q+h*e)["objective"]-evaluate(q-h*e)["objective"])/(2*h) for e in np.eye(arm.dof)])
        descent = -(np.eye(arm.dof)-np.linalg.pinv(jacobian)@jacobian)@gradient
        norm = np.linalg.norm(descent)
        if norm<1e-9:
            reason = "stationary_tangent"
            break
        for step in prior.STEPS:
            candidate,n,status = prior.project(arm,q+step*descent/norm,goal)
            trial = dict(iteration=iteration,step_rad=step,projection_steps=n,status=status,q_rad=candidate.tolist(),accepted=False)
            trials.append(trial)
            if status!="projected":
                continue
            test = witness(candidate)
            trial["witness"] = test
            if test["clear"] and test["objective"]<current["objective"]-1e-10:
                trial["accepted"] = True
                q,current = candidate,test
                break
        else:
            reason = "no_clear_decrease"
            break
    return dict(schema="daedalus.nominal_loaded_posture.v1",gravity_source_sha256=SHA,trace_sha256=gravity.SHA,
                **{k:evidence[k] for k in ("design_sha256","policy_sha256","reference_sha256","tcp_offset_m","periods")},
                payload_kg=.125,limits=limits,ranked_inputs=ranking,selected=worst,goal_m=goal.tolist(),
                max_iterations=prior.ITERATIONS,step_norms_rad=prior.STEPS,position_tolerance_m=prior.POSITION_TOL_M,
                original=original,final=current,trials=trials,stop_reason=reason,
                passes_static_screen=current["clear"] and current["objective"]<=1.)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
