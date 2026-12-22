"""One plant-matched, 40 Hz controller gain intervention on frozen development references."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from . import embodiment_development_policy_cadence as cadence

replay = cadence.replay
SOURCE = ("embodiment-development-policy-cadence-v1.json",
          "c3f580871b71a0691bf8d45be1ccd8f65b76ca2211a547fe97b3112006587f21")
KP = 45.


def clip_time(run):
    """Time actually integrated under a clipped command, including a partial final hold."""
    seconds = run["clipped_commands"]/cadence.CONTROL_HZ
    failure = run["failure"]
    if failure is not None and run["rows"][-1]["command"]["clipped_joints"]:
        seconds -= 1/cadence.CONTROL_HZ - failure["substep"]/run["plant_hz"]
    return seconds


def compare(before, after):
    rows = []
    for a,b in zip(before["deadlines"],after["deadlines"],strict=True):
        if a["tick"]!=b["tick"] or a["goal_m"]!=b["goal_m"]:
            raise ValueError("Unequal physical deadline or goal")
        delta = None if a["error_m"] is None or b["error_m"] is None else b["error_m"]-a["error_m"]
        rows.append(dict(tick=a["tick"],time_s=a["tick"]/cadence.CONTROL_HZ,baseline_error_m=a["error_m"],
                         changed_error_m=b["error_m"],change_m=delta,baseline_pass=a["passes"],changed_pass=b["passes"]))
    return rows


def evaluate(case,src,entry,ticks,goals):
    bc = replay.budget.bc
    arm = bc._changed_forearm_length(bc.build_arm(),entry["forearm_change_m"])
    knots = [np.array(r["q_rad"]) for r in src["samples"] if r["index"]==0]+[np.array(src["samples"][-1]["q_rad"])]
    if bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or bc._digest([q.tolist() for q in knots])!=case["knots_sha256"]:
        raise ValueError("Changed reference or plant")
    before = case["changed_run"]
    # The original runner reads module-level feedback gains. Each study worker
    # runs one replay at a time in its own process; restore its default on exit.
    feedback = replay.plant.fb
    original = feedback.KP
    if (original,feedback.KD)!=(36.,12.):
        raise ValueError("Unexpected feedback baseline")
    try:
        feedback.KP = KP
        after = replay.run(arm,knots,ticks,goals,cadence.PLANT_HZ,control_hz=cadence.CONTROL_HZ)
    finally:
        feedback.KP = original
    if after["rows"][0]!=before["rows"][0]:
        raise ValueError("Initial state or request changed")
    return {**{k:case[k] for k in ("policy","design_sha256","forearm_length_m","knots_sha256")},
            "baseline_run_sha256":bc._digest(before),"changed_run_sha256":bc._digest(after),
            "deadlines":compare(before,after),"baseline_clipped_commands":before["clipped_commands"],
            "baseline_clipped_s":clip_time(before),"changed_clipped_s":clip_time(after),
            "baseline_travel_or_nonfinite_stop":before["failure"],"changed_run":after}


def study():
    load = replay.budget.load
    source = load(*SOURCE)
    motion = load(*replay.SOURCE)
    entries = load(*replay.budget.ENTRY)["cases"]
    demo,sha = replay.budget.load_demo(replay.budget.bc.ROOT/"embodiment-demo-development-v1.json","development")
    times = [s["t"] for s in demo["samples"]]
    ticks = [round(t*cadence.CONTROL_HZ) for t in times]
    if ((source["kp"],source["kd"],source["changed_control_hz"],source["plant_hz"],source["payload_kg"],source["torque_limit_nm"])
            !=(36.,12.,40,400,1.520,10.) or source["motion_sha256"]!=replay.SOURCE[1] or sha!=source["demo_sha256"]
            or [t/40 for t in ticks]!=times or times!=motion["demo_times_s"]):
        raise ValueError("Frozen baseline, payload or timing changed")
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs=[]
        for c in source["cases"]:
            src,=[s for s in motion["results"] if (s["design_sha256"],s["policy"])==(c["design_sha256"],c["policy"])]
            entry,=[e for e in entries if e["rollout"][0]["design_sha256"]==c["design_sha256"]]
            jobs.append(pool.submit(evaluate,c,src,entry,ticks,[s["xyz"] for s in demo["samples"]]))
        cases=[j.result() for j in jobs]
    return dict(schema="daedalus.inspection_policy_gain.v1",baseline_sha256=SOURCE[1],motion_sha256=replay.SOURCE[1],
                baseline_kp=36.,changed_kp=KP,kd=12.,control_hz=40,plant_hz=400,payload_kg=1.520,limit_nm=10.,
                demo_sha256=sha,checkpoint_sha256=source["checkpoint_sha256"],teacher_sha256=source["teacher_sha256"],
                split=source["split"],trajectory_group_id=source["trajectory_group_id"],cases=cases,
                scope="Single prespecified gain change, one reused synthetic development path. Matched known point load "
                      "and rigid feedback simulation. No gain search, physical tracking, or hardware inference.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
