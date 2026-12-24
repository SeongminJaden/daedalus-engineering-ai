"""Frozen-model transfer from an independently authored joint seed to three new base-frame goals."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_design_support_duration as duration

source = duration.parent.source
SEED = (.02,-.48,.98,0.,-.50,.01)
GOALS = ((.499,.152,.001),(.507,.159,-.003),(.440,.260,.100))
TASK = dict(schema="daedalus.new_start_transfer_task.v1",seed_q_rad=SEED,goals_m=GOALS,
            required_indices=(0,1),control_index=2,frame="arm_base",split="pilot_new_start_test",
            provenance="Authored synthetic start and goals, locked before inference for this transfer test.")


def execution(arm, goal, command):
    if command is None:
        return dict(status="abstained",ik=None,static=None,dynamic=None)
    ik=source.panel.prior.retarget(arm,SEED,command,goal)
    if ik["status"]!="converged" or not ik["within_limits"]:
        return dict(status="ik_unavailable",ik=ik,static=None,dynamic=None)
    static=source.static.response(arm,source.static.beam.section(arm),ik,goal)
    rigid=duration.replay(arm,SEED,ik["q_rad"],goal,16)
    beam=duration.parent.beam.evaluate(arm,rigid,source.CAPS["peak_root_stress_pa"],source.CAPS["peak_tip_displacement_m"])
    return dict(status=beam["status"],ik=ik,static=dict(metrics=static,
                scenario_pass=ik["goal_pass"] and all(static[k]<=v for k,v in source.CAPS.items())),
                dynamic=dict(rigid=rigid,beam=beam))


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=duration.parent.SOURCE_SHA:
        raise ValueError("Fitted model report hash mismatch")
    parent=json.loads(raw)
    training_raw=(source.gate.data/source.bc.TRAIN).read_bytes()
    if hashlib.sha256(training_raw).hexdigest()!=parent["training_file_sha256"]:
        raise ValueError("Training lineage mismatch")
    original={tuple(s["goal_xyz"]) for e in json.loads(training_raw)["episodes"] for s in e["samples"]}
    if set(GOALS)&(original|set(source.TRAIN_GOALS)|set(source.TEST_GOALS)) or tuple(parent["seed_q_rad"])==SEED:
        raise ValueError("Reused seed or goal")
    if source.gate.adapter.contract()!=parent["baseline_contract"]:
        raise ValueError("Different frozen baseline")
    rows=[]
    changes=dict(source.static.source.stations.DESIGNS)
    for design in parent["rows"]:
        name=design["design"]
        model=design["model"]
        arm=source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(),changes[name])
        design_sha=source.digest(arm.model_dump(mode="json"))
        if source.digest(model)!=design["model_sha256"] or model["design_sha256"]!=design_sha or not arm.within_limits(SEED,tol=0.):
            raise ValueError("Design, seed or model mismatch")
        tool=forward_kinematics(arm,SEED).tool_position().tolist()
        for i,goal in enumerate(GOALS):
            if any(np.array_equal(np.subtract(goal,tool),x) for x in model["support"]):
                raise ValueError("Test displacement duplicates a fitting input")
            goal=list(goal)
            request=source.gate.adapter.make_request(tool,goal)
            baseline=source.gate.gated_infer(request)
            adapted=source.issue(model,request,design_sha)
            base_response=baseline["clone_response"]
            rows.append(dict(design=name,design_sha256=design_sha,model_sha256=design["model_sha256"],
                             index=i,goal_m=goal,request=request,baseline_gate=baseline,adapted_gate=adapted,
                             baseline=execution(arm,goal,base_response["command_target_xyz_m"] if base_response else None),
                             adapted=execution(arm,goal,adapted["command_m"])))
    eligible=[dict(design=name,method=method) for name in changes for method in ("baseline","adapted")
              if [r[method]["status"] for r in rows if r["design"]==name and r["index"] in (0,1)]==["pass","pass"]]
    return dict(schema="daedalus.design_support_new_start.v1",source_sha256=duration.parent.SOURCE_SHA,
                task=TASK,task_sha256=source.digest(TASK),baseline_contract=parent["baseline_contract"],
                training_file_sha256=parent["training_file_sha256"],duration_s=.5,control_hz=32,plant_hz=256,
                cap_nm=4.,goal_limit_m=.001,static_limits=source.CAPS,rows=rows,eligible=eligible)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fitted_report")
    print(json.dumps(study(parser.parse_args().fitted_report),sort_keys=True,indent=2,allow_nan=False))
