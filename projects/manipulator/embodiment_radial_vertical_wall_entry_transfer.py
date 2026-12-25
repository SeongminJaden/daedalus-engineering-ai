"""Paired first-subgoal transfer of two wall gauges across two reused vertical placements."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_prefix as prefix

PINS = {
    "seed-paths": "2f225779b5a475f04644e2542134550ae9f980c35aa6a18c20da07691834bd5f",
    "extended": "f7697fefd98fcf0054109f528b7d9abb61ba04389e263be41395dc800f5005ad",
    "placement-two": "71ddc80a32b15a92ebbd006161eec79a5d4758eebafe8573c90e7792d1bcff5d",
    "wall-prefix": "0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a",
}
GATES = {"completed","travel","unclipped","stock","tracking","stress_pa","displacement_m"}
digest = prefix.timing.digest


def summarize(run, state, endpoint, refs):
    trace = run["trace"]
    if (run["references_sha256"] != refs or digest(trace) != run["trace_sha256"]
            or any(trace[0][k] != v for k,v in state.items()) or set(run["checks"]) != GATES
            or run["passes"] != all(v is True for v in run["checks"].values())
            or (run["checks"]["completed"] and (len(trace)!=41 or trace[-1]["reference_q_rad"]!=endpoint))):
        raise ValueError("Unpaired reference, start, trace or gates")
    metrics = run["metrics"]
    return dict(trace_sha256=run["trace_sha256"], gates=run["checks"], passes=run["passes"],
                error_m=metrics["error_m"], peak_applied_nm=run["peak_applied_nm"],
                peak_stress_pa=metrics["peaks"]["stress_pa"]["stress_pa"], min_gap_mm=run["min_gap_mm"],
                peak_displacement_m=metrics["peaks"]["displacement_m"]["displacement_m"], clips=metrics["clips"])


def audit():
    paths = prefix.paths
    pin = paths.radial.previous.pinned
    src = {k:pin(prefix.ARCHIVE.with_name("embodiment-radial-vertical-"+k+"-v1.json"),v) for k,v in PINS.items()}
    action, old, other, revised = (src[k] for k in PINS)
    task1, task2 = old["task"], other["task"]
    if (task1!=action["task"] or task2!=revised["task"] or task1["family"]!=task2["family"]
            or task1["lineage"]!=task2["lineage"] or task1["split"]!=task2["split"] or task1["split"]!="held_out"
            or task1["trajectory_group_id"]==task2["trajectory_group_id"]):
        raise ValueError("Task placement identity mismatch")
    keys = ("model_sha256","limits","kp","kd","plant_hz","control_hz","payload_kg")
    if any(old[k]!=row[k] for row in (other,revised) for k in keys):
        raise ValueError("Policy or protocol mismatch")
    donor = paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02)
    arms = [paths.transfer.wall.section_arm(donor,(40,80,w)) for w in (3.5,4)]
    props = [paths.transfer.wall.properties(arm) for arm in arms]
    first40, = [c["run"] for c in old["new_cases"] if c["ticks"]==40]
    first2 = revised["rows"][0]
    pair2 = other["result"]["run"]
    chosen, = [s for s in action["seeds"] if s["name"]==action["selected_sampled_connection"]]
    start = old["prescribed_reset"]
    end = chosen["ik"]["retarget_q_rad"]
    if (old["design_sha256"]!=props[0]["design_sha256"] or other["design_sha256"]!=old["design_sha256"]
            or revised["properties"]!=props[1] or action["design_sha256"]!=old["design_sha256"]
            or action["model_sha256"]!=old["model_sha256"] or old["command_sha256"]!=digest(action["decision"])
            or old["seed"]!=chosen["name"] or old["end_q_rad"]!=end or start["q_rad"]!=action["start_q_rad"]
            or action["decision"]["command_m"]!=old["goal_m"] or other["decision"]!=first2["decision"]
            or other["goal_m"]!=first2["goal_m"] or other["prescribed_start"]!=revised["prescribed_start"]
            or other["request"]!=first2["request"] or not chosen["path"]["summary"]["sampled_pass"]
            or forward_kinematics(arms[1],start["q_rad"]).tool_position().tolist()!=action["request"]["tool_xyz"]):
        raise ValueError("Design, command, endpoint or placement-specific start mismatch")
    route = prefix.path_rows(arms[1],props[1],start["q_rad"],end,old)
    candidate = None
    if route["summary"]["sampled_pass"]:
        candidate = prefix.timing.replay(arms[1],start,end,40,old["goal_m"],old["limits"],
                                         prefix.timing.physics.schedule.stock_evaluator(arms[1]))
    rows = []
    for task,state,goal,target,decision,baseline,changed in (
            (task1,start,old["goal_m"],end,action["decision"],first40,candidate),
            (task2,other["prescribed_start"],other["goal_m"],first2["ik"]["ik"]["retarget_q_rad"],other["decision"],pair2,first2["run"])):
        refs = baseline["references_sha256"]
        rows.append(dict(task=task,goal_m=goal,initial_state_sha256=digest(state),endpoint_sha256=digest(target),
                         decision_sha256=digest(decision),references_sha256=refs,
                         by_wall_mm={"3.5":summarize(baseline,state,target,refs),
                                     "4.0":summarize(changed,state,target,refs) if changed else None}))
    return dict(schema="daedalus.vertical_wall_entry_transfer.v1",sources=PINS,**{k:old[k] for k in keys},
                duration_ticks=40, properties=props, rows=rows, new_static_screen=route["summary"],
                eligible_wall_mm=[w for w in ("3.5","4.0") if all(r["by_wall_mm"][w] and r["by_wall_mm"][w]["passes"] for r in rows)],
                scope="Matched conditional first subgoal from prescribed rest on two reused placements of one family")


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
