"""Attempt placement 02 subgoals five and six from the fourth-leg hold's achieved state."""
import json

from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_fourth_hold as hold
from . import embodiment_radial_vertical_wall_suffix as suffix

PARENT = "26bda5236ef1e6e25a9704b25d48d641d07171ac416ead260ea8bdecdb746f52"
ARCHIVE = hold.ARCHIVE.with_name("embodiment-radial-vertical-wall-after-hold-v1.json")
paths = suffix.paths
prefix = suffix.prefix
STATE = ("q_rad", "qd_rad_s", "reference_q_rad")


def attempt(arm, measure, model, state, goal, settings, src):
    tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    decision = paths.radial.predict(model, tool, goal)
    row = dict(handoff=state, request=dict(tool_xyz=tool, goal_xyz=goal), decision=decision,
               status="abstained", ik=None, path=None, run=None)
    if decision["command_m"] is None:
        return row
    seed = dict(name="carried_q", seed_rad=state["q_rad"], ik=settings)
    candidate, = paths.transfer.wall.parent.screen(arm, measure, [seed], dict(xyz_m=[decision["command_m"]]),
                                                  src["limits"], src["payload_kg"])
    row.update(ik=candidate, status="static_endpoint_failed")
    if not candidate["passes"]:
        return row
    end = candidate["ik"]["retarget_q_rad"]
    route = prefix.path_rows(arm, src["properties"], state["q_rad"], end, src)
    row.update(path=route, status="static_connection_failed")
    if route["summary"]["sampled_pass"]:
        run = prefix.timing.replay(arm, state, end, 40, goal, src["limits"], measure)
        row.update(run=run, status="passed" if run["passes"] else "failed")
    return row


def audit():
    pin = paths.radial.previous.pinned
    src = pin(hold.ARCHIVE, PARENT)
    roster = pin(prefix.ARCHIVE, suffix.PARENT)
    model_sha = paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model = pin(paths.radial.ARCHIVE, model_sha)["model"]
    goals = [s["goal_m"] for s in roster["successors"]]
    trace = src["trace"]
    donor = paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02)
    arm = paths.transfer.wall.section_arm(donor, (40, 80, 4))
    keys = ("task", "properties", "model_sha256", "payload_kg", "limits", "control_hz", "plant_hz", "kp", "kd",
            "achieved_commissioning")
    if (not src["passes"] or not all(src["checks"].values()) or src["periods_ticks"] != [56, 16]
            or trace[-1]["tick"] != 72 or src["start_s"] + trace[-1]["time_s"] != 6.25
            or prefix.timing.digest(trace) != src["trace_sha256"] or any(src[k] != roster[k] for k in keys)
            or prefix.timing.digest(model) != src["model_sha256"] or paths.transfer.wall.properties(arm) != src["properties"]
            or len(goals) != 3 or goals[0] != src["goal_m"] or not roster["prefix_passed"]):
        raise ValueError("Incompatible completed hold, goal roster, arm or policy")
    settings = roster["rows"][-1]["ik"]["ik"]
    state = {k:trace[-1][k] for k in STATE}
    measure = prefix.timing.physics.schedule.stock_evaluator(arm)
    rows = []
    for index, goal in enumerate(goals[1:]):
        row = dict(site=5+index, goal_m=goal, ticks=40, start_s=6.25+1.25*index, deadline_s=7.5+1.25*index)
        if state is None:
            row.update(status="blocked", handoff=None, request=None, decision=None, ik=None, path=None, run=None)
        else:
            row.update(attempt(arm, measure, model, state, goal, settings, src))
        rows.append(row)
        state = {k:row["run"]["trace"][-1][k] for k in STATE} if row["status"] == "passed" else None
    return dict(schema="daedalus.radial_vertical_wall_after_hold.v1",
                sources={hold.ARCHIVE.name:PARENT, prefix.ARCHIVE.name:suffix.PARENT, paths.radial.ARCHIVE.name:model_sha},
                **{k:src[k] for k in keys}, fourth_trace_sha256=src["trace_sha256"], rows=rows,
                final_waypoint_passed=all(row["status"] == "passed" for row in rows),
                scope="Two conditional legs on the reused synthetic placement after the fourth-leg hold")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
