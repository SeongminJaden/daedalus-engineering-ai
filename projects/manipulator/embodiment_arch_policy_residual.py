"""Fit one additive XYZ correction from two thin-arm development routes."""
from concurrent.futures import ProcessPoolExecutor
import json
import math

import numpy as np
from core.assembly import forward_kinematics

from . import embodiment_arch_command_feedback as previous

family = previous.family
dyn = previous.dynamics
bc = family.bc
base = family.base
DEV = dyn.arch.SOURCE
EVAL = dyn.SOURCE
ORIGIN = [.475,.18,.03]


def arms():
    ref = bc._changed_forearm_length(bc.build_arm(),.02)
    return ref,dyn.arch.wall.section_arm(ref,(50,70,2))


def fit(records, routes, arm):
    ids = {t["task_id"] for t in bc.tasks("development")}
    if (len(records)!=2 or len(routes)!=2 or {r["task_id"] for r in records}!=ids
            or {r["task_id"] for r in routes}!=ids):
        raise ValueError("Expected the two registered development tasks")
    observations = []
    for record in records:
        route, = (r for r in routes if r["task_id"]==record["task_id"])
        trial = route["policies"]["clone"]
        run = record["run"]
        if (route["split"]!="development" or record["split"]!="development" or route["task"]!="diagonal_sweep"
                or record["design_sha256"]!=bc._digest(arm.model_dump(mode="json"))
                or record["record_id"]!=route["record_id"] or record["reference_sha256"]!=bc._digest(trial)
                or record["feedback_sha256"]!=bc._digest(run) or run["failure"] is not None
                or (record["policy"],record["kp"],record["kd"],run["plant_hz"])!=("clone",36,12,800)):
            raise ValueError("Unmatched development evidence")
        deadlines = {s["time_s"]:s for s in run["sites"]}
        commands = {c["time_s"]:np.asarray(c["applied_nm"]) for c in run["commands"]}
        finish = max(deadlines)
        clock = sorted(set(commands)|set(deadlines)|{i/800 for i in range(math.ceil(finish*800))})
        q = np.array(trial["rows"][0]["retained_q_rad"])
        v = np.zeros_like(q)
        for t,end in zip(clock,clock[1:]+[None]):
            if t in deadlines and t>0:
                site = deadlines[t]
                err = np.subtract(trial["rows"][site["site"]]["goal_m"],forward_kinematics(arm,q).tool_position())
                if abs(np.linalg.norm(err)-site["error_m"])>1e-12:
                    raise ValueError("Signed reconstruction disagrees with source")
                observations.append(dict(split=route["split"],task_id=route["task_id"],record_id=route["record_id"],
                    design_sha256=record["design_sha256"],feedback_sha256=record["feedback_sha256"],
                    reference_sha256=record["reference_sha256"],site=site["site"],goal_minus_actual_m=err.tolist()))
            if end is not None:
                if t in commands:
                    applied=commands[t]
                q,v = base.fb.midpoint_step(arm,q,v,applied,end-t)
    if len(observations)!=6:
        raise ValueError("Incomplete development observations")
    return dict(algorithm="Unweighted least-squares constant XYZ intercept: mean of six signed goal-minus-actual vectors. "
                "Apply once after the first knot to each later frozen clone action. Unit gain; no grid or tuning.",
                observations=observations,bias_m=np.mean([o["goal_minus_actual_m"] for o in observations],axis=0).tolist())


def trial(arm,route,bias):
    q = list(family.paths.PROTOCOL["seed_rad"])
    p = family.paths.PROTOCOL
    rows = []
    for i,goal in enumerate(route["target_base_m"]):
        actual = forward_kinematics(arm,q).tool_position()
        req = previous.adapter.make_request(actual.tolist(),goal)
        res = previous.adapter.infer(req)
        target = np.asarray(res["command_target_xyz_m"])+(bias if i else np.zeros(3))
        ik = bc.solve_position(arm,target,q,p["tolerance_m"],p["limits_nm"],p["iterations_per_seed"],p["density_kg_m3"])
        if ik["success"]:
            q = ik["retarget_q_rad"]
        xyz = forward_kinematics(arm,q).tool_position()
        error = math.dist(goal,xyz)
        rows.append(dict(sample=i,goal_m=goal,observed_m=actual.tolist(),command_m=target.tolist(),ik=ik,
                         retained_q_rad=list(q),achieved_m=xyz.tolist(),goal_error_m=error,
                         passes=bool(ik["success"] and error<=p["tolerance_m"])))
    return dict(rows=rows,all_pass=all(r["passes"] for r in rows),passed_sites=sum(r["passes"] for r in rows))


def evaluate(job):
    idx, adapted, route, dt, bias = job
    arm = arms()[idx]
    path = trial(arm,route,bias if adapted else np.zeros(3))
    if [r["retained_q_rad"] for r in path["rows"][:1]]!=[route["policies"]["clone"]["rows"][0]["retained_q_rad"]]:
        raise ValueError("Changed common start")
    if not adapted and any(r["retained_q_rad"]!=o["retained_q_rad"] or r["command_m"]!=o["command_m"]
        for r,o in zip(path["rows"],route["policies"]["clone"]["rows"],strict=True)):
        raise ValueError("Frozen baseline no longer reproduces the command sequence")
    run = dyn.simulate(arm,path,dt,0.) if path["all_pass"] else None
    return dict(wall_mm=(4,2)[idx],adapted=adapted,design_sha256=bc._digest(arm.model_dump(mode="json")),
                path=path,path_sha256=bc._digest(path),run=run)


def study():
    load=base.retime.policy.segments.load
    dev=load(*DEV)
    records=[r for r in dev["development"] if (r["family"],r["shape"],r["kp"],r["kd"],r["policy"])==
             ("diagonal_sweep","50x70x2",36,12,"clone")]
    fit_data=fit(records,dev["development_references"],arms()[1])
    lock=bc._digest(fit_data)
    src=load(*EVAL)
    route,=(r for r in src["references"] if r["target_base_m"][0]==ORIGIN)
    spec=previous.adapter.contract()
    if (route["split"]!="held_out" or route["task"]!="arch" or route["task_id"] in {r["task_id"] for r in records}
            or not dev["checkpoint_sha256"]==src["checkpoint_sha256"]==spec["checkpoint_sha256"]):
        raise ValueError("Invalid evaluation partition or checkpoint")
    control,=(r for r in src["runs"] if r["record_id"]==route["record_id"] and r["shape"]=="50x70x2" and r["policy"]=="clone")
    dt=control["segment_s"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(evaluate,[(i,a,route,dt,fit_data["bias_m"]) for i in (0,1) for a in (False,True)]))
    thin=cases[2]["run"]
    if not np.allclose([s["error_m"] for s in thin["sites"]],[s["error_m"] for s in control["run"]["sites"]],rtol=0,atol=1e-12):
        raise ValueError("Thin frozen control differs from source")
    return dict(schema="daedalus.arch_policy_residual.v1",sources=dict([DEV,EVAL]),adapter_contract_sha256=bc._digest(spec),
        checkpoint_sha256=spec["checkpoint_sha256"],checkpoint_file_sha256=spec["checkpoint_file_sha256"],
        training=fit_data,fit_sha256=lock,split=route["split"],origin_m=ORIGIN,task_id=route["task_id"],
        record_id=route["record_id"],reference_sha256=control["reference_sha256"],seed_rad=family.paths.PROTOCOL["seed_rad"],
        seed_sha256=bc._digest(family.paths.PROTOCOL["seed_rad"]),segment_s=dt,protocol=dict(kp=36,kd=12,plant_hz=800,
        control_hz=40,torque_limit_nm=10,payload_kg=0,goal_tolerance_m=.001),cases=cases,
        scope="Two development translations of one synthetic family; evaluation reuses one previously tested arch origin. "
              "Signed constant fit on the 2 mm plant then tested on both walls with matched dynamics. One numerical rate; "
              "no new checkpoint training, independent population estimate, contact or structural allowable.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
