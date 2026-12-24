"""Compare frozen hull-gated clone and gain-one teacher using identical position IK."""
import hashlib
import json
import math

from core.assembly import forward_kinematics, inverse_kinematics

from . import embodiment_demo_clone_gate as gate
from .embodiment_demo import _changed_forearm_length, _digest, build_arm
from .embodiment_ik import _reach_sphere

TASK = dict(task_id="common-seed-three-stations-001", family="authored_common_seed_stations",
            split="development", provenance="Three explicitly authored Cartesian stations on a base-frame line",
            permitted_use=["paired_gated_clone_teacher_static_ik"], frame="arm_base", unit="m",
            targets_m=[[.574,.154,-.046],[.594,.154,-.046],[.614,.154,-.046]],
            seed_q_rad=[.08,-.12,.16,0.,.04,0.])
SETTINGS = dict(tolerance_m=.0001,max_iterations=100,damping=.001,step_limit=.2)
TASK_TOL_M = .001


def retarget(arm, seed, command, goal):
    center, radius = _reach_sphere(arm)
    excess = math.dist(command,center)-radius
    if excess > SETTINGS["tolerance_m"]:
        return dict(status="outside_command_reach_bound",outer_excess_m=excess,iterations=0,
                    q_rad=None,tcp_m=None,command_error_m=None,goal_error_m=None,goal_pass=None)
    result = inverse_kinematics(arm,command,q0=seed,**SETTINGS)
    xyz = forward_kinematics(arm,result.q).tool_position().tolist()
    error = math.dist(xyz,goal)
    within = bool(arm.within_limits(result.q,tol=0.))
    return dict(status="converged" if result.converged else "unresolved",outer_excess_m=excess,
                iterations=result.iterations,q_rad=result.q.tolist(),within_limits=within,tcp_m=xyz,
                command_error_m=math.dist(xyz,command),goal_error_m=error,goal_pass=within and error<=TASK_TOL_M)


def study():
    adapter = gate.adapter
    spec = adapter.contract()
    teacher, teacher_hash = gate.sim.load_policy(gate.data/gate.prior.TEACHER)
    raw = (gate.data/adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.prior.TRAIN_FILE_SHA or teacher_hash!=gate.prior.TEACHER_FILE_SHA:
        raise ValueError("Training or teacher archive changed")
    train = json.loads(raw)
    adapter.bc.verify(train)
    families = sorted({ep["task"]["family"] for ep in train["episodes"]})
    train_goals = {tuple(s["goal_xyz"]) for ep in train["episodes"] for s in ep["samples"]}
    if (teacher["gain"]!=1. or teacher["action"]!=spec["protocol"]["action"] or TASK["family"] in families
            or any(tuple(g) in train_goals for g in TASK["targets_m"])):
        raise ValueError("Policy semantics or task independence mismatch")
    rows = []
    seed = TASK["seed_q_rad"]
    task_sha = _digest(TASK)
    for name, delta in (("short",-.02),("nominal",0.),("long",.02)):
        arm = _changed_forearm_length(build_arm(),delta)
        design = _digest(arm.model_dump(mode="json"))
        tool = forward_kinematics(arm,seed).tool_position().tolist()
        for i,goal in enumerate(TASK["targets_m"]):
            pair = _digest([task_sha,i,seed])
            req = adapter.make_request(tool,goal)
            decision = gate.gated_infer(req)
            response = decision["clone_response"]
            teacher_delta = [teacher["gain"]*(g-x) for g,x in zip(goal,tool)]
            teacher_command = [x+d for x,d in zip(tool,teacher_delta)]
            clone_result = retarget(arm,seed,response["command_target_xyz_m"],goal) if response else None
            rows.append(dict(design=name,design_sha256=design,pair_id=pair,row_id=_digest([pair,design]),
                target_id=_digest(["arm_base","m",goal]),goal_m=goal,seed_q_rad=seed,observed_tool_m=tool,
                request=req,gate=decision,clone=clone_result,teacher_delta_m=teacher_delta,
                teacher_command_m=teacher_command,teacher=retarget(arm,seed,teacher_command,goal)))
    return dict(schema="daedalus.common_seed_clone_targets.v1",task=TASK,task_sha256=task_sha,
                training_families=families,training_sha256=gate.prior.TRAIN_FILE_SHA,
                training_content_sha256=train["content_sha256"],policy_contract=spec,teacher_sha256=teacher_hash,
                solver=SETTINGS,goal_tolerance_m=TASK_TOL_M,rows=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
