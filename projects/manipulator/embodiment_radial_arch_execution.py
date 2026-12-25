"""Replay a frozen radial command policy from the registered achieved arch handoff."""
import json

from core.assembly import forward_kinematics
from . import embodiment_arch_settled_origin_transfer as transfer
from . import embodiment_radial_gain_transfer as radial

RADIAL_SHA = "789a3ae53e190b01ef31a5f321015b77e3c33a60b2fdf92058781e3756f37973"
ARCHIVE = radial.ARCHIVE.with_name("embodiment-radial-arch-execution-v1.json")
settled = transfer.settled
digest = radial.bc._digest


def execute(arm, measure, goals, state, limits, decide, policy_hash):
    rows = []
    active = True
    for index, goal in enumerate(goals):
        tick = 80 + index*settled.N
        row = dict(site=index+1, goal_m=goal, deadline_s=(tick+settled.N)/32, status="blocked",
                   request=None, decision=None, ik=None, run=None)
        rows.append(row)
        if not active:
            continue
        active = False
        q = state["q_rad"]
        tool = forward_kinematics(arm,q).tool_position().tolist()
        request = dict(tool_xyz=tool,goal_xyz=goal,model_sha256=policy_hash)
        decision = decide(tool,goal)
        row.update(request=request,request_sha256=digest(request),decision=decision)
        if decision["command_m"] is None:
            row["status"] = "abstained"
            continue
        ik = radial.bc.solve_position(arm,decision["command_m"],q,.0001,[4.]*6,70,2700.)
        row["ik"] = ik
        if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
            row["status"] = "ik_failed"
            continue
        run = settled.phase(arm,measure,state,ik["retarget_q_rad"],goal,limits,tick)
        state = run["terminal"]
        active = all(v is True for v in run["checks"].values())
        row.update(run=run,status="passed" if active else "failed")
    return rows


def audit():
    pin = radial.previous.pinned
    source = pin(settled.ARCHIVE,transfer.SHA)
    frozen = pin(radial.ARCHIVE,RADIAL_SHA)
    model = frozen["model"]
    case = source["cases"]["short"]
    handoff = case["hold"]["terminal"]
    original = radial.bc._changed_forearm_length(radial.bc.build_arm(),-.02)
    arm = transfer.wall.section_arm(original,(40,80,3.5))
    if (digest(model) != frozen["model_sha256"] or case["design_sha256"] != transfer.wall.properties(arm)["design_sha256"]
            or source["task"]["task_id"] != frozen["rows"][0]["task_id"] or source["limits"] != settled.prior.LIMITS
            or (source["control_hz"],source["plant_hz"],source["kp"],source["kd"],source["payload_kg"]) != (32,256,36,12,.125)
            or source["adapted_sha256"] != frozen["frozen_residual_model_sha256"] or not case["released"]
            or not all(v is True for v in case["hold"]["checks"].values())):
        raise ValueError("Changed policy, task, design, handoff or protocol")
    goals = source["task"]["xyz_m"][1:]
    measure = settled.physics.schedule.stock_evaluator(arm)
    def branch(decide, sha):
        return execute(arm,measure,goals,handoff,source["limits"],decide,sha)
    original_rows = branch(lambda t,g: settled.prior.dispatch("baseline",None,t,g),radial.bc.CHECKPOINT_SHA)
    radial_rows = branch(lambda t,g: radial.predict(model,t,g),frozen["model_sha256"])
    if any(rows[0]["request"]["tool_xyz"] != case["sites"][0]["request"]["tool_xyz"]
           for rows in (original_rows,radial_rows)):
        raise ValueError("Changed initial policy observation")
    return dict(schema="daedalus.radial_arch_execution.v1",sources={settled.ARCHIVE.name:transfer.SHA,radial.ARCHIVE.name:RADIAL_SHA},
                task=source["task"],design_sha256=case["design_sha256"],handoff=handoff,handoff_sha256=digest(handoff),
                limits=source["limits"],control_hz=32,plant_hz=256,kp=36,kd=12,payload_kg=.125,
                handoff_time_s=2.5,leg_duration_s=.5,original_clone=original_rows,radial=radial_rows,
                archived_residual=case["sites"],archived_residual_sites_sha256=digest(case["sites"]),
                scope="Single reused synthetic arch origin; achieved-state feedback and finite stock checks")


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
