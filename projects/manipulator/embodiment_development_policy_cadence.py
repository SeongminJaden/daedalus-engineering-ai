"""Controller cadence change at fixed 400 Hz plant on frozen inspection waypoint paths."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from . import embodiment_development_policy_deadline_diagnostic as diagnostic

replay = diagnostic.replay
CONTROL_HZ = 40
PLANT_HZ = 400


def compare(before,after):
    pairs=[]
    for a,b in zip(before["deadlines"],after["deadlines"],strict=True):
        if a["tick"]*CONTROL_HZ!=b["tick"]*replay.CLOCK or a["goal_m"]!=b["goal_m"]:
            raise ValueError("Unmatched waypoint or times")
        ra=next((r for r in before["rows"] if r["tick"]==a["tick"]),None)
        rb=next((r for r in after["rows"] if r["tick"]==b["tick"]),None)
        pairs.append(dict(time_s=a["tick"]/replay.CLOCK,goal_m=a["goal_m"],
                          baseline_goal_error_m=a["error_m"],changed_goal_error_m=b["error_m"],
                          goal_error_change_m=b["error_m"]-a["error_m"] if None not in (a["error_m"],b["error_m"]) else None,
                          baseline_reference_error_m=ra["reference_error_m"] if ra else None,
                          changed_reference_error_m=rb["reference_error_m"] if rb else None,
                          baseline_pass=a["passes"],changed_pass=b["passes"]))
    return pairs


def evaluate(case,source,entry,ticks,goals):
    bc=replay.budget.bc
    arm=bc._changed_forearm_length(bc.build_arm(),entry["forearm_change_m"])
    knots=[np.array(s["q_rad"]) for s in source["samples"] if s["index"]==0]+[np.array(source["samples"][-1]["q_rad"])]
    if bc._digest([q.tolist() for q in knots])!=case["knots_sha256"] or bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
        raise ValueError("Changed trajectory or geometry")
    before,=[r for r in case["runs"] if r["plant_hz"]==PLANT_HZ]
    after=replay.run(arm,knots,ticks,goals,PLANT_HZ,control_hz=CONTROL_HZ)
    if after["rows"][0]!=before["rows"][0]:
        raise ValueError("Control and plant initial conditions differ")
    return dict(policy=case["policy"],design_sha256=case["design_sha256"],knots_sha256=case["knots_sha256"],
                forearm_length_m=case["forearm_length_m"],baseline_run_sha256=bc._digest(before),
                deadline_comparison=compare(before,after),changed_run=after,
                baseline_clipped_commands=before["clipped_commands"],baseline_peak_requested_nm=before["peak_requested_nm"])


def study():
    budget=replay.budget
    prior=budget.load(*diagnostic.SOURCE)
    motion=budget.load(*replay.SOURCE)
    entries=budget.load(*budget.ENTRY)["cases"]
    demo,sha=budget.load_demo(budget.bc.ROOT/"embodiment-demo-development-v1.json","development")
    times=[s["t"] for s in demo["samples"]]
    ticks=[round(t*CONTROL_HZ) for t in times]
    if (sha!=prior["demo_sha256"] or times!=motion["demo_times_s"] or any(t!=i/CONTROL_HZ for t,i in zip(times,ticks))
            or prior["source_sha256"]!=replay.SOURCE[1] or prior["payload_kg"]!=replay.LOAD
            or (prior["kp"],prior["kd"],prior["limit_nm"])!=(replay.plant.fb.KP,replay.plant.fb.KD,replay.LIMIT)):
        raise ValueError("Changed source or feedback protocol")
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs=[]
        for c in prior["cases"]:
            p,=[r for r in motion["results"] if (r["policy"],r["design_sha256"])==(c["policy"],c["design_sha256"])]
            entry,=[e for e in entries if e["rollout"][0]["design_sha256"]==c["design_sha256"]]
            jobs.append(pool.submit(evaluate,c,p,entry,ticks,[s["xyz"] for s in demo["samples"]]))
        cases=[j.result() for j in jobs]
    return dict(schema="daedalus.inspection_policy_cadence.v1",baseline_sha256=diagnostic.SOURCE[1],
                motion_sha256=replay.SOURCE[1],demo_sha256=sha,trajectory_group_id=prior["trajectory_group_id"],
                split=prior["split"],teacher_sha256=prior["teacher_sha256"],checkpoint_sha256=prior["checkpoint_sha256"],
                baseline_control_hz=replay.CLOCK,changed_control_hz=CONTROL_HZ,plant_hz=PLANT_HZ,
                payload_kg=replay.LOAD,kp=prior["kp"],kd=prior["kd"],torque_limit_nm=replay.LIMIT,
                goal_tolerance_m=replay.GOAL_TOL,cases=cases,
                scope="One additional controller cadence on the same deterministic rigid development trajectories; "
                      "matched known payload, ideal sensing and torque updates, no real-time scheduling or hardware evidence.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
