"""One static action per demonstration site from a frozen synthetic Cartesian controller."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from core.assembly import forward_kinematics
from .arm import build_arm
from .embodiment_cartesian import SEED
from .embodiment_demo import load_demo, _unique_fields
from .embodiment_ik import solve_position
from .embodiment_pilot import _digest
from .startup_torque import _changed_forearm_length


OBSERVATION = dict(version="cartesian_observation.v1",fields=["tool_xyz","goal_xyz"],axes=["x","y","z"],
                   frame="arm_base",unit="m")
ACTION = dict(version="cartesian_action.v1",field="tool_delta_xyz",axes=["x","y","z"],frame="arm_base",unit="m")


def load_policy(path):
    raw = Path(path).read_bytes()
    doc = json.loads(raw,object_pairs_hook=_unique_fields)
    keys = {"schema","kind","observation","action","mapping","gain","content_sha256"}
    if not isinstance(doc,dict) or set(doc)!=keys:
        raise ValueError("Invalid policy fields")
    if doc["content_sha256"]!=_digest({k:v for k,v in doc.items() if k!="content_sha256"}):
        raise ValueError("Policy content digest mismatch")
    if (doc["schema"]!="daedalus.frozen_policy.v1" or doc["kind"]!="synthetic_fixture"
            or doc["observation"]!=OBSERVATION or doc["action"]!=ACTION or doc["mapping"]!="gain_times_goal_minus_tool"):
        raise ValueError("Unsupported policy mapping or contract")
    if type(doc["gain"]) not in (int,float) or not 0<=doc["gain"]<=1:
        raise ValueError("Gain must be finite and between zero and one")
    return doc,hashlib.sha256(raw).hexdigest()


def policy_rows(policy_path,demo_path,expected_split=None):
    policy,policy_file = load_policy(policy_path)
    demo,demo_file = load_demo(demo_path,expected_split)
    ref = build_arm()
    group = _digest([demo["frame"],demo["units"],demo["samples"]])
    for change in (-.02,0.,.02):
        arm = _changed_forearm_length(ref,change)
        design = _digest(arm.model_dump(mode="json"))
        tool = forward_kinematics(arm,SEED).tool_position().tolist()
        for i,sample in enumerate(demo["samples"]):
            goal = sample["xyz"]
            action = [policy["gain"]*(g-x) for g,x in zip(goal,tool)]
            command = [x+dx for x,dx in zip(tool,action)]
            result = solve_position(arm,command,SEED,.005,[10.]*6,100,2700.)
            actual = forward_kinematics(arm,result["retarget_q_rad"]).tool_position().tolist()
            error = math.dist(actual,goal)
            pair = _digest([group,i])
            yield dict(schema="daedalus.policy_evaluation.v1",kind=policy["kind"],policy_sha256=policy["content_sha256"],
                       policy_file_sha256=policy_file,demo_file_sha256=demo_file,demo_sha256=demo["content_sha256"],
                       trajectory_group_id=group,pair_id=pair,split=demo["split"],sample=i,time_s=sample["t"],
                       row_id=_digest(["policy_eval.v1",policy["content_sha256"],demo["content_sha256"],design,i]),
                       design_sha256=design,forearm_change_m=change,seed_q_rad=SEED,
                       joint_names=[j.name for j in arm.actuated_joints()],payload_kg=0.,assumed_density_kg_m3=2700.,
                       permitted_use=demo["permitted_use"],observation=[tool,goal],action_m=action,command_target_m=command,achieved_m=actual,
                       command_screen=result,goal_error_m=error,success=result["success"] and error<=.005)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in policy_rows(args.policy,args.demo,args.expect_split):
            print(json.dumps(row,allow_nan=False,sort_keys=True))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
