"""Finite first-mark duration choice on a single commissioned assembly and frozen command."""
import json

from . import embodiment_bayonet_wall_mark_retime as parent

SHA = "57566c103a20e6e6b8a1212c33824f25df10b4c1cbc516db37c0f72be6376deb"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bayonet-mark-duration-choice-v1.json")
TICKS = (40, 48, 64)
GATES = {"completed", "unclipped", "stock", "tracking", "stress_pa", "displacement_m"}


def select(rows):
    if sorted(r["ticks"] for r in rows) != sorted(TICKS):
        raise ValueError("Incomplete or duplicated duration roster")
    return min((r["ticks"] for r in rows if r["gates"].keys() == GATES
                and all(value is True for value in r["gates"].values())), default=None)


def audit():
    mark = parent.mark
    pin = parent.source.radial.previous.pinned
    trial = pin(parent.ARCHIVE, SHA)
    old = pin(mark.ARCHIVE, parent.SHA)
    prefix = pin(mark.prep.ARCHIVE, mark.PREFIX_SHA)
    state = mark.checked_release(prefix)
    if (trial["baseline_sha256"] != parent.SHA or trial["prefix_sha256"] != mark.PREFIX_SHA
            or trial["identity"] != prefix["identity"] or trial["limits"] != prefix["limits"]
            or trial["start_sha256"] != parent.source.digest(state) or state != old["start"]
            or trial["request"] != old["request"] or trial["decision"] != old["first_mark"]["decision"]
            or trial["end_q_rad"] != old["first_mark"]["ik"]["retarget_q_rad"]
            or set(trial["original"]["checks"]) != GATES or trial["passed"]):
        raise ValueError("Changed task, assembly, command, start or controls")
    donor = parent.source.radial.bc._changed_forearm_length(parent.source.radial.bc.build_arm(), -.02)
    arm = parent.source.transfer.wall.section_arm(donor, (40, 80, 4.))
    if parent.source.transfer.wall.properties(arm)["design_sha256"] != trial["identity"]["arm_sha256"]:
        raise ValueError("Different arm")
    measure = mark.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    protocol = pin(ARCHIVE.with_name("embodiment-arch-commissioning-dynamics-v1.json"), prefix["protocol_sha256"])
    setup = dict(protocol, limits=trial["limits"])
    rows = []
    for ticks in TICKS:
        run = mark.prep.movement(arm, measure, state, trial["end_q_rad"], trial["request"]["goal_xyz"],
                                 ticks, trial["identity"]["inertia_kg_m2"], setup)
        gates = {key: run["checks"][key] for key in sorted(GATES)}
        rows.append(dict(ticks=ticks, deadline_s=4.5+ticks/32, gates=gates, run=run))
    selected = select(rows)
    handoff = next((mark.prep.baseline.parity.state(r["run"]["trace"][-1])
                    for r in rows if r["ticks"] == selected), None)
    return dict(schema="daedalus.bayonet_mark_duration_choice.v1", retime_sha256=SHA,
                first_mark_sha256=parent.SHA, prefix_sha256=mark.PREFIX_SHA, identity=trial["identity"],
                task_sha256=trial["task_sha256"], policy_sha256=trial["policy_sha256"],
                request=trial["request"], decision=trial["decision"], ik_sha256=trial["ik_sha256"],
                start_sha256=trial["start_sha256"], limits=trial["limits"], start_s=4.5,
                failed_controls=[dict(ticks=16, **trial["original"]),
                                 dict(ticks=32, checks=trial["mark_gates"], trace_sha256=trial["run"]["trace_sha256"],
                                      clipped_commands=trial["run"]["clipped_commands"],
                                      peak_requested_nm=trial["run"]["peak_requested_nm"],
                                      terminal_error_m=trial["run"]["trace"][-1]["error_m"])],
                rows=rows, selected_ticks=selected, handoff=handoff,
                second_mark="unassessed" if handoff else "blocked", contact=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
