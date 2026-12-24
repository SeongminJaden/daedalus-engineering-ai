"""Bounded deterministic subgoal supervisor for the frozen clone at four authored panel corners."""
import hashlib
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_authored_panel_standoff as panel

PARENT_SHA = "619e4e5cbfb7dffa1bb514c7d3d5ee0d33aabef0f6aa74582269a5d60a0aebbc"
RULE = dict(task_id="authored-panel-supported-subgoals-001",split="development",
            permitted_use=["synthetic_static_supervised_subgoal_comparison"],
            max_actions=3,min_predicted_improvement_m=1e-12,goal_tolerance_m=.001,
            fallback="nearest predicted endpoint among unique training displacements; lexicographic XYZ tie break")


def actions():
    gate=panel.gate
    raw=(gate.data/gate.adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.prior.TRAIN_FILE_SHA:
        raise ValueError("Training file changed")
    data=json.loads(raw)
    gate.adapter.bc.verify(data)
    if any(ep["task"]["split"]!="train" or ep["task"]["family"]==panel.TASK["family"] for ep in data["episodes"]):
        raise ValueError("Unexpected training or evaluation split")
    return sorted({tuple(np.subtract(s["goal_xyz"],s["tool_xyz"]).tolist())
                   for ep in data["episodes"] for s in ep["samples"]})


def choose(tool, goal, candidates):
    current=math.dist(tool,goal)
    choices=[(math.dist(np.add(tool,d),goal),tuple(d)) for d in candidates]
    if not choices:
        return None
    error, d=min(choices)
    return np.add(tool,d).tolist() if current-error>RULE["min_predicted_improvement_m"] else None


def run(arm, seed, goal, candidates):
    q=list(seed)
    history=[]
    for _ in range(RULE["max_actions"]):
        tool=forward_kinematics(arm,q).tool_position().tolist()
        previous=math.dist(tool,goal)
        if previous<=RULE["goal_tolerance_m"]:
            break
        req=panel.gate.adapter.make_request(tool,goal)
        direct=panel.gate.gated_infer(req)
        row=dict(q_before=q,tool_before_m=tool,original_goal_m=goal,before_error_m=previous,
                 direct_request=req,direct_gate=direct,subgoal_request=None,subgoal_gate=None,ik=None)
        history.append(row)
        response=direct["clone_response"]
        if response is None:
            candidate=choose(tool,goal,candidates)
            if candidate is None:
                row["status"]="no_predicted_decrease"
                break
            request=panel.gate.adapter.make_request(tool,candidate)
            decision=panel.gate.gated_infer(request)
            row.update(subgoal_request=request,subgoal_gate=decision)
            response=decision["clone_response"]
            if response is None:
                row["status"]="subgoal_gate_abstained"
                break
        ik=panel.prior.retarget(arm,q,response["command_target_xyz_m"],goal)
        row["ik"]=ik
        if ik["status"]!="converged" or not ik["within_limits"]:
            row["status"]="ik_failed"
            break
        q=ik["q_rad"]
        row["status"]="applied"
        if ik["goal_error_m"]>=previous:
            row["status"]="applied_without_decrease"
            break
    end=forward_kinematics(arm,q).tool_position().tolist()
    err=math.dist(end,goal)
    passed=err<=RULE["goal_tolerance_m"]
    stop="goal_reached" if passed else history[-1]["status"]
    if stop=="applied":
        stop="action_budget"
    return dict(history=history,issued=sum(r["direct_gate"]["clone_response"] is not None or
                (r["subgoal_gate"] is not None and r["subgoal_gate"]["clone_response"] is not None) for r in history),
                final_q_rad=q,final_tcp_m=end,final_error_m=err,goal_pass=passed,termination=stop)


def study():
    candidates=actions()
    control=panel.study()
    raw=(json.dumps(control,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:
        raise ValueError("Panel control identity mismatch")
    cases=[]
    for c,delta in zip(control["cases"],(-.02,0.,.02),strict=True):
        arm=panel.prior._changed_forearm_length(panel.prior.build_arm(),delta)
        if panel.prior._digest(arm.model_dump(mode="json"))!=c["design_sha256"]:
            raise ValueError("Design mismatch")
        rows=[]
        for src in c["rows"]:
            old=src["after_standoff"]
            new=run(arm,old["seed_q_rad"],src["goal_m"],candidates) if old else None
            if new and new["history"] and new["history"][0]["direct_gate"]!=old["decision"]:
                raise ValueError("Original gate decision changed")
            rows.append(dict(pair_id=src["pair_id"],row_id=src["row_id"],goal_m=src["goal_m"],
                             standoff_ik=src["standoff_ik"],original=old,supervised=new))
        cases.append(dict(design=c["design"],design_sha256=c["design_sha256"],rows=rows))
    return dict(schema="daedalus.panel_subgoal_adapter.v1",rule=RULE,rule_sha256=panel.prior._digest(RULE),
                parent_sha256=PARENT_SHA,panel_task_sha256=control["task_sha256"],
                sources={k:control[k] for k in ("training_sha256","training_content_sha256","contract","teacher_sha256")},
                training_displacements_m=candidates,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
