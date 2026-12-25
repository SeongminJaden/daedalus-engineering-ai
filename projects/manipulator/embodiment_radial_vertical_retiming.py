"""Compare three fixed durations for one prescribed-rest short-arm vertical connection."""
import json
import numpy as np
from . import embodiment_radial_vertical_timed_connection as baseline

SHA = "c2ff8172526f7ac1da123a803a5781868fdaeccc6712d93e578e3e05268fb931"
ARCHIVE = baseline.ARCHIVE.with_name("embodiment-radial-vertical-retiming-v1.json")
physics = baseline.paths.transfer.settled.physics
digest = baseline.paths.radial.bc._digest


def replay(arm, reset, end, ticks, goal, limits, measure):
    knots = [reset["reference_q_rad"],end]
    refs = [dict(time_s=i/32,reference_q_rad=physics.loaded.reference(knots,[ticks],i)[0].tolist())
            for i in range(ticks+1)]
    sim,beam=physics.loaded.phase(arm,np.array(reset["q_rad"]),np.array(reset["qd_rad_s"]),
                                knots,[ticks],goal,refs,limits)
    trace=sim["trace"]
    if any(trace[0][k]!=reset[k] for k in reset):
        raise ValueError("Changed prescribed rest")
    stock=[measure(s) for s in trace]
    failures=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    checks=dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==ticks,travel=sim["stop"] is None,
                unclipped=sim["clipped_commands"]==0,stock=not failures and all(len(s["pairs"])==10 for s in stock))
    return dict(trace=trace,trace_sha256=digest(trace),references_sha256=digest(refs),
                metrics=physics.parent.metrics(sim,beam),stock_sha256=digest(stock),
                min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),failed_pairs=failures,
                peak_applied_nm=max(abs(x) for s in trace if s["command"] for x in s["command"]["applied_nm"]),
                checks=checks,passes=all(v is True for v in checks.values()))


def shortest(cases):
    gates={"completed","travel","unclipped","stock","tracking","stress_pa","displacement_m"}
    return min((c["ticks"] for c in cases if set(c["run"]["checks"])==gates and
                all(v is True for v in c["run"]["checks"].values())),default=None)


def audit():
    pin=baseline.paths.radial.previous.pinned
    src=pin(baseline.ARCHIVE,SHA)
    parent=pin(baseline.paths.ARCHIVE,baseline.PARENT)
    selected,=[r for r in parent["seeds"] if r["name"]==parent["selected_sampled_connection"]]
    end=selected["ik"]["retarget_q_rad"]
    reset=src["prescribed_reset"]
    arm=baseline.paths.transfer.wall.section_arm(baseline.paths.radial.bc._changed_forearm_length(
        baseline.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    if (src["command_sha256"]!=digest(parent["decision"]) or src["seed"]!=selected["name"]
            or src["model_sha256"]!=parent["model_sha256"] or src["task"]!=parent["task"]
            or reset["q_rad"]!=parent["start_q_rad"] or reset["reference_q_rad"]!=reset["q_rad"]
            or reset["qd_rad_s"]!=[0.]*6 or src["design_sha256"]!=baseline.paths.transfer.wall.properties(arm)["design_sha256"]
            or (src["authored_ticks"],src["control_hz"],src["plant_hz"],src["payload_kg"],src["kp"],src["kd"])!=(8,32,256,.125,36,12)
            or src["limits"]!=parent["limits"] or src["run"]["trace_sha256"]!=digest(src["run"]["trace"])):
        raise ValueError("Protocol or source identity mismatch")
    measure=physics.schedule.stock_evaluator(arm)
    cases=[]
    for ticks in (8,16,24):
        run=src["run"] if ticks==8 else replay(arm,reset,end,ticks,parent["decision"]["command_m"],src["limits"],measure)
        original=next((s["task_error_m"] for s in run["trace"] if s["tick"]==8),None)
        cases.append(dict(ticks=ticks,deadline_s=ticks/32,extra_time_s=(ticks-8)/32,
                          error_at_original_deadline_m=original,reused=ticks==8,run=run))
    return dict(schema="daedalus.radial_vertical_retiming.v1",sources={baseline.ARCHIVE.name:SHA,baseline.paths.ARCHIVE.name:baseline.PARENT},
                **{k:src[k] for k in ("task","design_sha256","model_sha256","command_sha256","seed","payload_kg","source_subgoal_time_s",
                                     "prescribed_reset","limits","kp","kd","control_hz","plant_hz","achieved_handoff")},
                goal_m=parent["decision"]["command_m"],end_q_rad=end,cases=cases,selected_ticks=shortest(cases),
                scope="Exploratory single synthetic leg; minimum among three tested durations only; successors unexecuted")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
