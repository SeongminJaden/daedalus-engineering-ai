"""Replay the frozen radial policy on one arch origin with a changed short-arm wall."""
import json

from core.assembly import forward_kinematics
from . import embodiment_radial_arch_execution as source
from . import embodiment_arch_preparation_sections as sections

BASELINE_SHA = "2d0bc0551cb2a6c36594a530a388ab88a611d0af58a342ba76b13527a29e371b"
WALL_PREFIX_SHA = "0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a"
WALL_PREFIX = source.ARCHIVE.with_name("embodiment-radial-vertical-wall-prefix-v1.json")
STATE = ("q_rad","qd_rad_s","reference_q_rad")


def validate_chain(rows,state,goals):
    active = True
    for i,row in enumerate(rows):
        if row["site"]!=i+1 or row["goal_m"]!=goals[i] or row["deadline_s"]!=3+i/2:
            raise ValueError("Changed task site or clock")
        if not active:
            if row["status"]!="blocked" or any(row[k] is not None for k in ("request","decision","ik","run")):
                raise ValueError("Execution after failed predecessor")
            continue
        run = row["run"]
        if run:
            if any(run["start"][k]!=state[k] for k in STATE) or run["start_tick"]!=80+i*16:
                raise ValueError("Discontinuous achieved handoff")
            if all(v is True for v in run["checks"].values())!=(row["status"]=="passed"):
                raise ValueError("Inconsistent physical verdict")
            state=run["terminal"]
        elif row["status"] not in ("abstained","ik_failed","blocked_static_start"):
            raise ValueError("Missing physical evidence")
        active=row["status"]=="passed"
    if len(rows)!=len(goals):
        raise ValueError("Incomplete goal roster")


def audit():
    pin=source.radial.previous.pinned
    saved=pin(source.ARCHIVE,BASELINE_SHA)
    frozen=pin(source.radial.ARCHIVE,source.RADIAL_SHA)
    wall_id=pin(WALL_PREFIX,WALL_PREFIX_SHA)["properties"]
    task=saved["task"]
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm=source.transfer.wall.section_arm(donor,(40,80,4))
    baseline=source.transfer.wall.section_arm(donor,(40,80,3.5))
    props=source.transfer.wall.properties(arm)
    old_props=source.transfer.wall.properties(baseline)
    state=saved["handoff"]
    model=frozen["model"]
    goals=task["xyz_m"][1:]
    if (props!=wall_id or old_props["design_sha256"]!=saved["design_sha256"]
            or source.digest(model)!=frozen["model_sha256"] or source.digest(state)!=saved["handoff_sha256"]
            or task["family"]!="arch" or task["split"]!="held_out" or task["task_id"]!=source.digest(["arch",task["xyz_m"]])
            or len(goals)!=3 or any(r["family"]=="arch" or r["task_id"]==task["task_id"] for r in model["training_rows"])
            or (saved["control_hz"],saved["plant_hz"],saved["kp"],saved["kd"],saved["payload_kg"],
                saved["handoff_time_s"],saved["leg_duration_s"])!=(32,256,36,12,.125,2.5,.5)):
        raise ValueError("Incompatible design, training lineage or protocol")
    old=saved["radial"]
    validate_chain(old,state,goals)
    if forward_kinematics(arm,state["q_rad"]).tool_position().tolist()!=old[0]["request"]["tool_xyz"]:
        raise ValueError("Mismatched initial policy observation")
    static,=sections.evaluate(arm,props,[dict(index=0,q_rad=state["q_rad"])],saved)
    if all(v is True for v in static["checks"].values()):
        rows=source.execute(arm,source.settled.physics.schedule.stock_evaluator(arm),goals,state,saved["limits"],
                            lambda tool,goal:source.radial.predict(model,tool,goal),frozen["model_sha256"])
        if rows[0]["decision"]!=old[0]["decision"] or rows[0]["request"]!=old[0]["request"]:
            raise ValueError("Changed frozen initial request or command")
    else:
        rows=[dict(site=i+1,goal_m=g,deadline_s=3+i/2,status="blocked" if i else "blocked_static_start",
                   request=None,decision=None,ik=None,run=None) for i,g in enumerate(goals)]
    validate_chain(rows,state,goals)
    return dict(schema="daedalus.radial_arch_wall_transfer.v1",sources={source.ARCHIVE.name:BASELINE_SHA,
                source.radial.ARCHIVE.name:source.RADIAL_SHA,WALL_PREFIX.name:WALL_PREFIX_SHA},task=task,
                model_sha256=frozen["model_sha256"],train_content_sha256=model["train_content_sha256"],
                handoff=state,handoff_sha256=saved["handoff_sha256"],**{k:saved[k] for k in
                ("limits","control_hz","plant_hz","kp","kd","payload_kg","handoff_time_s","leg_duration_s")},
                baseline_properties=old_props,candidate_properties=props,candidate_static_start=static,
                baseline_rows_sha256=source.digest(old),baseline_verdicts=[r["status"] for r in old],candidate=rows,
                all_task_gates_passed=all(r["status"]=="passed" for r in rows),candidate_commissioning=None,
                scope="One reused synthetic arch origin conditional on the 3.5 mm arm's achieved handoff")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
