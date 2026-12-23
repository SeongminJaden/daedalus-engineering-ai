"""Dispatch a pinned XYZ clone only inside its synthetic training displacement hull.

On abstention the supervisor supplies the existing gain-one target to deterministic
position IK. All runs use the same development demonstration, speed-limited joint
increments and static holding check. A hull test does not certify motion safety.
"""
from functools import lru_cache
import hashlib
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_demo_clone_rollout as prior

adapter, sim, data = prior.adapter, prior.rollout, prior.source.DATA
PARENT = "embodiment-demo-clone-rollout-v1.json"
PARENT_SHA = "54a3d7ddba735cff3b1c0c7b96ec7560f1ba15c19837f43e5cc5992e12ce93f1"
GATE = "daedalus.training_displacement_gate.v1"
EPS_M = 1e-12


@lru_cache(maxsize=1)
def _planes():
    raw = (data/adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=prior.TRAIN_FILE_SHA:
        raise ValueError("Unexpected training archive")
    train = json.loads(raw)
    adapter.bc.verify(train)
    adapter.contract()
    checkpoint = json.loads((data/adapter.bc.CHECKPOINT).read_bytes())
    if (checkpoint["train_sha256"]!=train["content_sha256"]
            or any(e["task"]["split"]!="train" for e in train["episodes"])):
        raise ValueError("Training lineage mismatch")
    inputs = [np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]]
    planes = ConvexHull(np.unique(inputs,axis=0)).equations
    planes.setflags(write=False)
    return planes


def gated_infer(request):
    if not isinstance(request,dict) or not {"tool_xyz","goal_xyz"} <= request.keys():
        raise ValueError("Missing XYZ request")
    if request != adapter.make_request(request["tool_xyz"],request["goal_xyz"]):
        raise ValueError("Invalid request or contract digest")
    planes = _planes()
    delta = np.subtract(request["goal_xyz"],request["tool_xyz"])
    if not np.isfinite(delta).all():
        raise ValueError("Nonfinite displacement")
    distance = float(max(planes[:,:3]@delta+planes[:,3]))
    inside = distance <= EPS_M
    return dict(schema=GATE, request_sha256=request["request_sha256"],training_file_sha256=prior.TRAIN_FILE_SHA,
                max_signed_facet_distance_m=distance,tolerance_m=EPS_M,
                status="issued" if inside else "abstained_outside_hull",
                clone_response=adapter.infer(request) if inside else None)


def study():
    raw = (data/PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:
        raise ValueError("Unexpected control archive")
    parent=json.loads(raw)
    doc,source=sim.load_demo(data/prior.source.SOURCE,"development")
    teacher,teacher_sha=sim.load_policy(data/prior.TEACHER)
    if (source!=parent["sources"][prior.source.SOURCE] or teacher_sha!=prior.TEACHER_FILE_SHA
            or teacher["gain"]!=1 or "kinematic_rollout" not in doc["permitted_use"]
            or adapter.contract()!=parent["checkpoint_contract"]):
        raise ValueError("Incompatible source")
    runs=[]
    for tc,cc in zip(parent["runs"][::2],parent["runs"][1::2],strict=True):
        arm=sim._changed_forearm_length(sim.build_arm(),tc["change_m"])
        design=sim._digest(arm.model_dump(mode="json"))
        if design!=tc["design_sha256"] or design!=cc["design_sha256"]:
            raise ValueError("Design mismatch")
        q=np.asarray(parent["initial_q_rad"])
        rows=[]
        for i,(t,h,goal) in enumerate(sim._schedule(doc["samples"],parent["dt_s"])):
            before=q.copy()
            tool=sim.forward_kinematics(arm,q).tool_position()
            request=adapter.make_request(tool.tolist(),goal.tolist())
            decision=gated_infer(request)
            response=decision["clone_response"]
            command=(tool+(goal-tool)).tolist() if response is None else response["command_target_xyz_m"]
            ik=None
            clipped=False
            if h:
                ik=sim.solve_position(arm,command,q,parent["position_tolerance_m"],parent["static_torque_caps_nm"],
                                      100,parent["density_kg_m3"])
                wanted=np.asarray(ik["retarget_q_rad"])-q
                bound=h*parent["speed_cap_rad_s"]
                applied=np.clip(wanted,-bound,bound)
                clipped=bool(np.any(wanted!=applied))
                q=q+applied
            actual=sim.forward_kinematics(arm,q).tool_position()
            torque=sim.joint_torques(arm,q,parent["density_kg_m3"])
            err=math.dist(actual,goal)
            within=bool(arm.within_limits(q,tol=0.))
            rows.append(dict(tick=i,time_s=float(t),elapsed_s=h,request=request,decision=decision,
                             target_source="teacher_after_abstention" if response is None else "clone",
                             command_m=command,ik=ik,q_before_rad=before.tolist(),q_rad=q.tolist(),
                             actual_m=actual.tolist(),error_m=err,goal_pass=err<=parent["position_tolerance_m"],
                             within_joint_limits=within,speed_clipped=clipped,static_holding_nm=torque.tolist(),
                             torque_pass=bool(np.all(np.abs(torque)<=parent["static_torque_caps_nm"]))))
            if not within:
                break
        def summary(trace):
            return dict(final_error_m=trace[-1]["error_m"],terminal_goal_pass=trace[-1]["goal_pass"],
                        failed_ticks=[r["tick"] for r in trace if not r["goal_pass"]],
                        torque_failures=sum(not r["torque_pass"] for r in trace))
        runs.append(dict(change_m=tc["change_m"],design_sha256=design,rows=rows,trace_sha256=sim._digest(rows),
                         issued_ticks=[r["tick"] for r in rows if r["decision"]["status"]=="issued"],
                         terminal_tick=rows[-1]["tick"],termination="completed" if within else "joint_limit",
                         gated=summary(rows),teacher=summary(tc["rows"]),ungated=summary(cc["rows"]),
                         teacher_trace_sha256=tc["trace_sha256"],ungated_trace_sha256=cc["trace_sha256"]))
    return dict(schema="daedalus.demo_clone_gate_rollout.v1",gate_version=GATE,scope=__doc__,
                sources={PARENT:PARENT_SHA,**parent["sources"]},checkpoint_contract=parent["checkpoint_contract"],
                demo_id=doc["demo_id"],split=doc["split"],trajectory_group_id=parent["trajectory_group_id"],runs=runs)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
