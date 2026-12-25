"""Eight-tick prescribed-rest replay for the static wrist-pitch-minus vertical connection."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_seed_paths as paths
from . import embodiment_demo_pose_schedule as schedule

PARENT = "2f225779b5a475f04644e2542134550ae9f980c35aa6a18c20da07691834bd5f"
ARCHIVE = paths.ARCHIVE.with_name("embodiment-radial-vertical-timed-connection-v1.json")


def audit():
    pin=paths.radial.previous.pinned
    parent=pin(paths.ARCHIVE,PARENT)
    commission=pin(paths.commission.ARCHIVE,paths.PARENT)
    preflight=paths.commission.composition.preflight
    demo_id=commission["task"]["demo_id"]
    doc=pin(preflight.tasks.MANIFEST.with_name(demo_id+".json"),preflight.FILES[demo_id])
    candidate,=[r for r in parent["seeds"] if r["name"]==parent["selected_sampled_connection"]]
    first=commission["subgoals"][0]
    hz,ticks=commission["control_hz"],first["authored_tick"]
    arm=paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    props=paths.transfer.wall.properties(arm)
    if ((hz,ticks)!=(32,8) or first["authored_time_s"]!=ticks/hz
            or parent["decision"]!=first["decision"] or props["design_sha256"]!=parent["design_sha256"]
            or doc["content_sha256"]!=parent["task"]["content_sha256"] or "kinematic_rollout" not in doc["permitted_use"]
            or candidate["name"]!="wrist_pitch_minus" or not candidate["path"]["summary"]["sampled_pass"]):
        raise ValueError("Incompatible selected connection or schedule")
    start,end=parent["start_q_rad"],candidate["ik"]["retarget_q_rad"]
    reference=paths.transfer.settled.physics.loaded.reference
    metrics=schedule.quintic_interval(start,end,ticks/hz)
    tcp0,tcp1=[forward_kinematics(arm,q).tool_position() for q in (start,end)]
    line=tcp1-tcp0
    samples=[]
    for tick in range(ticks+1):
        q,v,a=reference([start,end],[ticks],tick)
        tcp=forward_kinematics(arm,q).tool_position()
        chord_fraction=float(np.clip((tcp-tcp0)@line/(line@line),0,1))
        samples.append(dict(index=tick,time_s=tick/hz,q_rad=q.tolist(),qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist(),
                            reference_tcp_m=tcp.tolist(),distance_to_endpoint_chord_m=math.dist(tcp,tcp0+chord_fraction*line)))
    checked=paths.transfer.settled.prep.task.rest.sections.evaluate(arm,props,samples,commission)
    for row,static in zip(samples,checked,strict=True):
        row["static"]=static
    if not np.allclose(samples[-1]["q_rad"],end,rtol=0,atol=1e-14):
        raise ValueError("Quintic endpoint drift")
    physics=paths.transfer.settled.physics
    refs=[dict(time_s=r["time_s"],reference_q_rad=r["q_rad"]) for r in samples]
    goal=parent["decision"]["command_m"]
    sim,beam=physics.loaded.phase(arm,np.array(start),np.zeros(6),[start,end],[ticks],goal,refs,commission["limits"])
    trace=sim["trace"]
    measure=physics.schedule.stock_evaluator(arm)
    stock=[measure(r) for r in trace]
    if (trace[0]["q_rad"]!=start or trace[0]["reference_q_rad"]!=start or trace[0]["qd_rad_s"]!=[0.]*6
            or math.dist(forward_kinematics(arm,start).tool_position(),parent["request"]["tool_xyz"])>1e-14):
        raise ValueError("Prescribed reset or frozen command input mismatch")
    bad_pairs=[dict(tick=r["hold_tick"],pair=p) for r in stock for p in r["pairs"] if p["status"]!="positive_gap"]
    checks=dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==ticks,
                travel=sim["stop"] is None,unclipped=sim["clipped_commands"]==0,
                stock=not bad_pairs and all(len(r["pairs"])==10 for r in stock))
    outcome=dict(trace=trace,trace_sha256=paths.radial.bc._digest(trace),references_sha256=paths.radial.bc._digest(refs),
                 metrics=physics.parent.metrics(sim,beam),stock_sha256=paths.radial.bc._digest(stock),
                 min_gap_mm=min(p["distance_mm"] for r in stock for p in r["pairs"]),failed_pairs=bad_pairs,
                 peak_applied_nm=max(abs(v) for r in trace if r["command"] for v in r["command"]["applied_nm"]),
                 checks=checks,passes=all(v is True for v in checks.values()))
    return dict(schema="daedalus.radial_vertical_timed_connection.v1",
                sources={paths.ARCHIVE.name:PARENT,paths.commission.ARCHIVE.name:paths.PARENT,demo_id+".json":preflight.FILES[demo_id]},
                task=parent["task"],design_sha256=parent["design_sha256"],model_sha256=parent["model_sha256"],
                command_sha256=parent["issued_command_sha256"],seed=candidate["name"],payload_kg=parent["payload_kg"],
                permitted_use=doc["permitted_use"],achieved_handoff=commission["dynamic_handoff"],source_subgoal_time_s=first["source_reference_s"],
                authored_ticks=ticks,control_hz=hz,duration_s=ticks/hz,limits=commission["limits"],
                joint_names=[j.name for j in arm.actuated_joints()],peak_abs_speed_rad_s=metrics["peak_abs_speed_rad_s"],
                peak_abs_acceleration_rad_s2=metrics["peak_abs_acceleration_rad_s2"],samples=samples,
                endpoint_reference_error_m=math.dist(samples[-1]["reference_tcp_m"],parent["decision"]["command_m"]),
                prescribed_reset=dict(q_rad=start,qd_rad_s=[0.]*6,reference_q_rad=start),
                plant_hz=256,kp=36,kd=12,run=outcome,
                successors=[dict(authored_tick=r["authored_tick"],status="unassessed_outside_first_leg" if outcome["passes"] else "blocked_failed_first_leg") for r in commission["subgoals"][1:]],
                scope="Conditional synthetic restart, one 8-tick leg. Achieved commissioning handoff unassessed.")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
