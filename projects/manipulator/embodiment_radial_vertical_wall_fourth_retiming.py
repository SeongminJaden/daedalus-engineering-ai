"""One 56-tick replay of the previously screened fourth-subgoal IK endpoint."""
import json

from . import embodiment_radial_vertical_wall_fourth_seeds as source

PARENT = "b1b3c11e7afa1ea60549868df02f51eb1e90709fc71d4cd4219c76cc1db39b33"
ARCHIVE = source.ARCHIVE.with_name("embodiment-radial-vertical-wall-fourth-retiming-v1.json")
timing = source.prefix.timing


def audit():
    paths = source.suffix.paths
    src = paths.radial.previous.pinned(source.ARCHIVE, PARENT)
    control = src["result"]["run"]
    selected, = [s for s in src["result"]["seeds"] if s["name"] == "wrist_pitch_minus"]
    endpoint = selected["ik"]["retarget_q_rad"]
    donor = paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02)
    arm = paths.transfer.wall.section_arm(donor, (40, 80, 4))
    if (src["result"]["selected"] != selected["name"] or not selected["path"]["summary"]["sampled_pass"]
            or src["properties"] != paths.transfer.wall.properties(arm)
            or src["goal_m"] != src["decision"]["command_m"] or src["decision"]["status"] != "issued"
            or timing.digest(control["trace"]) != control["trace_sha256"]
            or any(control["trace"][0][k] != v for k, v in src["handoff"].items())
            or control["trace"][-1]["reference_q_rad"] != endpoint
            or {k for k,v in control["checks"].items() if not v} != {"stress_pa", "tracking"}
            or (src["ticks"], src["start_s"], src["deadline_s"]) != (40, 4., 5.25)
            or (src["kp"], src["kd"], src["control_hz"], src["plant_hz"], src["payload_kg"]) != (36, 12, 32, 256, .125)):
        raise ValueError("Incompatible control, candidate, command or handoff")
    run = timing.replay(arm, src["handoff"], endpoint, 56, src["goal_m"], src["limits"],
                        timing.physics.schedule.stock_evaluator(arm))
    errors = {row["tick"]: row["task_error_m"] for row in run["trace"]}
    return dict(schema="daedalus.radial_vertical_wall_fourth_retiming.v1",
                sources={source.ARCHIVE.name:PARENT},
                **{k:src[k] for k in ("task","model_sha256","properties","request","decision","goal_m","handoff",
                                      "prefix_terminal_trace_sha256","achieved_commissioning","kp","kd","control_hz",
                                      "plant_hz","payload_kg","limits","start_s")},
                selected_seed=selected["name"], ik_sha256=timing.digest(selected["ik"]), endpoint_q_rad=endpoint,
                control=dict(ticks=40, deadline_s=5.25, **{k:control[k] for k in
                             ("trace_sha256","references_sha256","min_gap_mm","peak_applied_nm","metrics","checks","passes")}),
                ticks=56, deadline_s=5.75, extra_time_s=.5, old_deadline_error_m=errors.get(40),
                revised_deadline_error_m=errors.get(56), run=run, successor_runs=[],
                scope="Exploratory single-leg revised schedule on the reused synthetic placement")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
