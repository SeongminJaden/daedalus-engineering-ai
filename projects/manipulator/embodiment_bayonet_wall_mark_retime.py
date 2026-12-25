"""Double the first mark's duration once, preserving the achieved start and issued endpoint."""
import json
from . import embodiment_bayonet_wall_first_mark as mark

source = mark.source
SHA = "54a90eec5d863da7496797b07aee3f3c3fdf2f9dd0349fd314a6c69a0b899e45"
ARCHIVE = mark.ARCHIVE.with_name("embodiment-bayonet-wall-mark-retime-v1.json")


def audit():
    pin = source.radial.previous.pinned
    old = pin(mark.ARCHIVE, SHA)
    prefix = pin(mark.prep.ARCHIVE, mark.PREFIX_SHA)
    state = mark.checked_release(prefix)
    first = old["first_mark"]
    control = first["run"]
    end = first["ik"]["retarget_q_rad"]
    goal = old["request"]["goal_xyz"]
    if (old["prefix_sha256"] != mark.PREFIX_SHA or state != old["start"]
            or old["identity"] != prefix["identity"] or old["limits"] != prefix["limits"]
            or old["task_sha256"] != prefix["task_sha256"] or goal != prefix["goals_m"][0]
            or control["trace_sha256"] != source.digest(control["trace"])
            or control["trace"][-1]["reference_q_rad"] != end
            or [k for k,v in control["checks"].items() if not v] != ["unclipped"]):
        raise ValueError("Different handoff, reference, control failure or simulated design")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    if source.transfer.wall.properties(arm)["design_sha256"] != old["identity"]["arm_sha256"]:
        raise ValueError("Changed assembly")
    measure = mark.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    protocol_name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(protocol_name),prefix["protocol_sha256"])
    run = mark.prep.movement(arm,measure,state,end,goal,32,old["identity"]["inertia_kg_m2"],
                            dict(protocol,limits=old["limits"]))
    # Terminal joint error and speed are commissioning-only diagnostics.
    gates = {key:run["checks"][key] for key in control["checks"]}
    passed = all(value is True for value in gates.values())
    return dict(schema="daedalus.bayonet_wall_mark_retime.v1",baseline_sha256=SHA,
                prefix_sha256=mark.PREFIX_SHA,task_sha256=old["task_sha256"],policy_sha256=old["policy_sha256"],
                identity=old["identity"],limits=old["limits"],start_sha256=old["start_sha256"],
                request=old["request"],decision=first["decision"],ik_sha256=source.digest(first["ik"]),end_q_rad=end,
                clocks_s=dict(start=4.5,original_deadline=5.,revised_deadline=5.5),
                original=dict(trace_sha256=control["trace_sha256"],checks=control["checks"],
                              clipped_commands=control["clipped_commands"],peak_requested_nm=control["peak_requested_nm"],
                              terminal_error_m=control["terminal_error_m"]),
                original_deadline_error_m=next((r["error_m"] for r in run["trace"] if r["tick"]==16),None),
                run=run,mark_gates=gates,passed=passed,
                handoff=mark.prep.baseline.parity.state(run["trace"][-1]) if passed else None,
                second_mark="unassessed" if passed else "blocked",contact=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
