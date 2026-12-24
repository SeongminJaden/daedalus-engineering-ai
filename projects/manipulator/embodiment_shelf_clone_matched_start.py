"""Match the initial TCP position of the short shelf arm using nominal position IK."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_clone_morphology as previous

SHA = "c3b8535838c61e12b5a611eb1837464d2569dee7cc223fd84bdd88cfc3b63993"
ARCHIVE = previous.ARCHIVE.with_name("embodiment-shelf-clone-matched-start-v1.json")
first, sequence = previous.first, previous.sequence


def audit():
    pin=first.source.prior.bundle.pinned
    control=pin(previous.ARCHIVE,SHA)
    learned=pin(first.source.ARCHIVE,first.SHA)
    model=learned["model"]
    arm=sequence.loaded.assembly()
    short, *_=sequence.sites.short.sources()
    seed=control["common_seed_rad"]
    target=forward_kinematics(short,seed).tool_position().tolist()
    goals=[r["goal_m"] for r in control["nominal"]["rows"]]
    if (previous.digest(arm.model_dump(mode="json"))!=control["nominal"]["design_sha256"]
        or previous.digest(short.model_dump(mode="json"))!=control["short"]["design_sha256"]
        or previous.digest(model)!=control["policy_sha256"] or target!=control["short"]["start_tcp_m"]
        or seed!=learned["seed_q_rad"] or control["deadlines_s"]!=[3.,7.5,12.]
        or control["common_start_velocity_rad_s"]!=[0.]*6 or control["payload_kg"]!=sequence.loaded.MASS):
        raise ValueError("Unmatched morphology, policy, timing or initial state")
    ik=sequence.sites.ik.solve_position(arm,target,seed,.0001,[4.]*6,70,2700.)
    q=ik["retarget_q_rad"]
    tool=forward_kinematics(arm,q).tool_position().tolist()
    zeros=np.zeros(6)
    holding=sequence.loaded.payload.torque(arm,np.array(q),zeros,zeros,control["payload_kg"]).tolist()
    matched=ik["position_status"]=="reached" and ik["within_joint_limits"]
    report=dict(schema="daedalus.shelf_clone_matched_start.v1",sources={previous.ARCHIVE.name:SHA,first.source.ARCHIVE.name:first.SHA},
                **{k:control[k] for k in ("source_task_id","source_record_id","task","split","policy_sha256","common_seed_rad",
                     "common_start_velocity_rad_s","deadlines_s","payload_kg","controller_hz","plant_hz","limits","kp","kd")},
                short=control["short"],nominal_design_sha256=control["nominal"]["design_sha256"],
                original_nominal=control["nominal"],goals_m=goals,
                initialization=dict(ik=ik,matched=matched,target_tcp_m=target,achieved_tcp_m=tool,
                    loaded_gravity_only_nm=holding,loaded_gravity_within_cap=max(map(abs,holding))<=control["limits"]["torque_cap_nm"],
                    residual_m=math.dist(tool,target),joint_delta_rad=np.subtract(q,seed).tolist(),
                    joint_delta_norm_rad=math.dist(q,seed)))
    first_row=dict(site=0,goal_m=goals[0],request=None,decision=None,run=None,command_to_goal_m=None,status="initialization_failed")
    attempt=None
    if matched:
        req=dict(tool_xyz=tool,goal_xyz=goals[0],model_sha256=control["policy_sha256"],design_sha256=report["nominal_design_sha256"])
        decision=first.source.prior.issue(model,tool,goals[0])
        seed_map=dict(first.first.timing.prior.via.direct.postures.precedent.seeds(q))
        protocol=dict(goal_m=goals[0],ik_seed_q_rad=seed_map["elbow_reflected"],start_q_rad=q,
                      start_qd_rad_s=control["common_start_velocity_rad_s"],periods=[36,60],limits=control["limits"])
        attempt=first.execute(arm,protocol,decision)
        command=decision["command_target_xyz_m"]
        first_row.update(request=req,request_sha256=previous.digest(req),decision=decision,
                         run=attempt if command is not None else None,planner_seed_rad=protocol["ik_seed_q_rad"],
                         status="abstained" if command is None else "passed" if attempt["passes"] else "failed",
                         command_to_goal_m=None if command is None else math.dist(command,goals[0]))
    rows=[first_row]+sequence.advance(arm,model,goals,attempt,control["limits"])
    return dict(report,rows=rows,sequence_pass=all(r["status"]=="passed" for r in rows))


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
