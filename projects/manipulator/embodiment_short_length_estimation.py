"""Estimate one forearm-length correction from differences of synthetic base-frame TCP observations."""
import argparse
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_short_length_factorial as factorial

SHA = "04406481004da32faaaca96105dd025df8580d00c15f32cdcf10474fcd995704"
FIT_Q = ((0.,-.4,.7,.1,-.2,0.),(.3,-.6,.8,-.15,.25,.1),(-.25,.15,.55,.2,-.3,-.1))
CHECK_Q = (.18,-.35,.65,-.23,.33,.06)


def observe(arm,q):
    return dict(q_rad=list(q),tcp_m=forward_kinematics(arm,q).tool_position().tolist())


def estimate(nominal, observations):
    axes,errors=[],[]
    for observation in observations:
        q=np.asarray(observation["q_rad"],dtype=float)
        xyz=np.asarray(observation["tcp_m"],dtype=float)
        if (q.shape!=(6,) or xyz.shape!=(3,) or not np.isfinite(q).all() or not np.isfinite(xyz).all()
                or not nominal.within_limits(q,tol=0.)):
            raise ValueError("Invalid calibration pose or observation")
        pose=forward_kinematics(nominal,q)
        axes.append(pose.link_transforms["forearm"][:3,0])
        errors.append(xyz-pose.tool_position())
    if len(axes)<2:
        raise ValueError("At least two directions are needed for differential calibration")
    x=np.array(axes)-np.mean(axes,axis=0)
    y=np.array(errors)-np.mean(errors,axis=0)
    singular=float(np.linalg.norm(x))
    if singular<=1e-9:
        raise ValueError("Unobservable differential forearm length")
    delta=float(np.sum(x*y)/(singular**2))
    if nominal.link("forearm").length_m+delta<=0:
        raise ValueError("Estimated forearm is nonpositive")
    return dict(delta_m=delta,rank=1,centered_design_singular_value=singular,
                differential_residual_m=float(np.linalg.norm(y-x*delta)))


def study(path):
    lib=factorial.calibration.lengths
    parent=lib.factorial.load(path,SHA)
    factory=factorial.factory
    nominal=factory._changed_forearm_length(factory.build_arm(),-.02)
    protocol=parent["protocol"]
    seed=protocol["seed_q_rad"]
    if seed!=list(lib.transfer.SEED) or tuple(seed) in (*FIT_Q,CHECK_Q) or CHECK_Q in FIT_Q:
        raise ValueError("Calibration, validation or task seed mismatch")
    rows=[]
    for true_offset in (-.0005,.0005):
        # Only observation generation, the physical plant and post-fit scoring use the true offset.
        plant=lib.candidate(nominal,true_offset)
        observations=[observe(plant,q) for q in FIT_Q]
        fit=estimate(nominal,observations)
        model=factory._changed_forearm_length(nominal,fit["delta_m"])
        check=observe(plant,CHECK_Q)
        check_error=math.dist(check["tcp_m"],forward_kinematics(model,CHECK_Q).tool_position())
        cases=[]
        for old in [r for r in parent["rows"] if r["offset_m"]==true_offset]:
            goal=old["goal_m"]
            req=lib.source.gate.adapter.make_request(forward_kinematics(plant,seed).tool_position().tolist(),goal)
            if req!=old["request"] or factory._digest(plant.model_dump(mode="json"))!=old["actual_plant_sha256"]:
                raise ValueError("Changed policy observation or actual plant")
            command=old["gate"]["command_m"]
            ik=run=None
            status="abstained"
            if command is not None:
                ik=factory.retarget(model,seed,command,goal)
                status="ik_unavailable"
                if ik["status"]=="converged" and ik["within_limits"]:
                    run=factorial.mixed(plant,model,seed,ik["q_rad"],goal,protocol)
                    status=run["beam"]["status"]
            cases.append(dict(index=old["index"],goal_m=goal,request_sha256=req["request_sha256"],gate=old["gate"],
                              ik=ik,run=run,status=status,matched_control=old["cells"][0],nominal_control=old["cells"][3]))
        rows.append(dict(actual_offset_m=true_offset,actual_design_sha256=factory._digest(plant.model_dump(mode="json")),
                         estimated_design_sha256=factory._digest(model.model_dump(mode="json")),
                         observations=observations,fit=fit,holdout=check,holdout_residual_m=check_error,cases=cases))
    return dict(schema="daedalus.short_length_estimate.v1",factorial_sha256=SHA,protocol=protocol,duration_s=.625,
                frozen_policy_sha256=parent["frozen_policy_sha256"],observation_type="synthetic noiseless TCP in arm base",
                rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("factorial_report")
    print(json.dumps(study(parser.parse_args().factorial_report),sort_keys=True,indent=2,allow_nan=False))
