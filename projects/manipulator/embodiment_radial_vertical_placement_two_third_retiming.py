"""One 48-tick intervention after the second placement's 40-tick stress failure."""
import json
from . import embodiment_radial_vertical_placement_two_third_leg as source
from . import embodiment_radial_vertical_retiming as timing

PARENT="b9f8c64a0cf44571dbb5715019b70d5fd4af7802df5309ff010544c3ebe2f113"
ARCHIVE=source.ARCHIVE.with_name("embodiment-radial-vertical-placement-two-third-retiming-v1.json")


def audit():
    pin=source.paths.radial.previous.pinned
    src=pin(source.ARCHIVE,PARENT)
    previous=pin(source.second.ARCHIVE,source.PARENT)
    control=src["result"]["run"]
    preceding=previous["result"]["run"]
    state=src["handoff"]
    selected,=[s for s in src["result"]["seeds"] if s["name"]==src["result"]["selected"]]
    end=selected["ik"]["retarget_q_rad"]
    goal=src["request"]["goal_xyz"]
    donor=source.paths.radial.bc._changed_forearm_length(source.paths.radial.bc.build_arm(),-.02)
    arm=source.paths.transfer.wall.section_arm(donor,(40,80,3.5))
    if (src["second_trace_sha256"]!=timing.digest(preceding["trace"]) or src["design_sha256"]!=source.paths.transfer.wall.properties(arm)["design_sha256"]
            or control["trace_sha256"]!=timing.digest(control["trace"]) or any(state[k]!=preceding["trace"][-1][k] for k in state)
            or any(state[k]!=control["trace"][0][k] for k in state) or src["decision"]["command_m"]!=goal
            or [k for k,v in control["checks"].items() if not v]!=["stress_pa"] or src["waypoint_passed"]
            or not selected["path"]["summary"]["sampled_pass"] or (src["kp"],src["kd"],src["control_hz"],src["plant_hz"],src["payload_kg"])!=(36,12,32,256,.125)
            or (src["start_tick"],src["deadline_tick"])!=(80,120)):
        raise ValueError("Changed handoff, reference, protocol or failed control")
    run=timing.replay(arm,state,end,48,goal,src["limits"],timing.physics.schedule.stock_evaluator(arm))
    original_deadline=next((r["task_error_m"] for r in run["trace"] if r["tick"]==40),None)
    return dict(schema="daedalus.radial_vertical_placement_two_third_retiming.v1",sources={source.ARCHIVE.name:PARENT,source.second.ARCHIVE.name:source.PARENT},
                **{k:src[k] for k in ("task","design_sha256","model_sha256","first_trace_sha256","second_trace_sha256","handoff",
                                      "prescribed_start","achieved_commissioning","source_reference_s","request","decision","start_tick",
                                      "kp","kd","plant_hz","control_hz","payload_kg","limits")},selected_seed=selected["name"],ik_sha256=timing.digest(selected["ik"]),
                end_q_rad=end,baseline=dict(duration_ticks=40,deadline_s=src["deadline_s"],trace_sha256=control["trace_sha256"],
                                            checks=control["checks"],metrics=control["metrics"],min_gap_mm=control["min_gap_mm"]),
                duration_ticks=48,deadline_tick=128,deadline_s=4.,extra_s=.25,error_at_3_75s_m=original_deadline,run=run,
                waypoint_passed=run["passes"],successors=[dict(goal_m=s["goal_m"],status="unassessed_outside_scope" if run["passes"]
                                                             else "blocked_by_predecessor") for s in src["successors"]],
                scope="One exploratory retiming of an observed failed leg, using achieved predecessor handoff")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
