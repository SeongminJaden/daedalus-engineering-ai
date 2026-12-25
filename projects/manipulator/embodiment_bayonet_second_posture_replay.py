"""One 48-tick paired replay for the statically selected second-mark IK endpoint."""
import json

from . import embodiment_bayonet_second_mark_postures as postures

duration, source, prep = postures.duration, postures.source, postures.prep
SHA = "4586656133f5fc3b599d918a692c8c8a8c2c16c4a158ee6abd91edcb1e392520"
ARCHIVE = postures.ARCHIVE.with_name("embodiment-bayonet-second-posture-replay-v1.json")
TICKS = 48


def selected_endpoint(screen):
    index = postures.select(screen["rows"])
    if index is None or index != screen["selected_index"]:
        raise ValueError("No verified static selection")
    selected = screen["rows"][index]
    if not all(selected["checks"].values()) or selected["ik"]["position_status"] != "reached":
        raise ValueError("Invalid static endpoint")
    return selected


def audit():
    pin = source.radial.previous.pinned
    screen = pin(postures.ARCHIVE, SHA)
    history = pin(duration.ARCHIVE, postures.SHA)
    baseline = pin(duration.second.ARCHIVE, duration.SHA)
    prefix = pin(duration.second.choice.ARCHIVE, duration.second.SHA)
    first = duration.second.checked_handoff(prefix)
    start = prefix["handoff"]
    control, = [r for r in history["rows"] if r["ticks"] == TICKS]
    old = control["run"]
    choice = selected_endpoint(screen)
    if (screen["duration_sha256"] != postures.SHA or history["baseline_sha256"] != duration.SHA
            or baseline["first_mark_trace_sha256"] != first["run"]["trace_sha256"]
            or source.digest(start) != screen["start_sha256"] or start != baseline["start"]
            or any(screen[k] != history[k] for k in ("identity","limits","decision","policy_sha256","task_sha256","start_sha256"))
            or screen["decision"]["command_m"] != history["request"]["goal_xyz"]
            or prep.baseline.parity.state(old["trace"][0]) != start or source.digest(old["trace"]) != old["trace_sha256"]
            or old["trace"][-1]["reference_q_rad"] != screen["rows"][screen["baseline_index"]]["ik"]["retarget_q_rad"]):
        raise ValueError("Changed handoff, original endpoint, command or physical protocol")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40,80,4.))
    if source.transfer.wall.properties(arm)["design_sha256"] != screen["identity"]["arm_sha256"]:
        raise ValueError("Assembly mismatch")
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    setup = dict(pin(ARCHIVE.with_name(name),prep.commission.PINS[name]),limits=screen["limits"])
    measure = prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    endpoint = choice["ik"]["retarget_q_rad"]
    run = prep.movement(arm,measure,start,endpoint,history["request"]["goal_xyz"],TICKS,
                        screen["identity"]["inertia_kg_m2"],setup)
    gates = {k:run["checks"][k] for k in sorted(duration.GATES)}
    passed = all(v is True for v in gates.values())
    return dict(schema="daedalus.bayonet_second_posture_replay.v1",postures_sha256=SHA,
                duration_sha256=postures.SHA,first_mark_trace_sha256=first["run"]["trace_sha256"],
                start_sha256=source.digest(start),identity=screen["identity"],policy_sha256=screen["policy_sha256"],
                task_sha256=screen["task_sha256"],decision=screen["decision"],request=history["request"],
                selected_index=screen["selected_index"],selected_ik_sha256=source.digest(choice["ik"]),endpoint_q_rad=endpoint,
                static_checks=choice["checks"],limits=screen["limits"],start_s=history["start_s"],deadline_s=control["deadline_s"],
                control=dict(trace_sha256=old["trace_sha256"],gates=control["gates"],clipped_commands=old["clipped_commands"],
                             peak_requested_nm=old["peak_requested_nm"],terminal_error_m=old["trace"][-1]["error_m"]),
                run=run,gates=gates,passed=passed,placement_release=prep.baseline.parity.state(run["trace"][-1]) if passed else None,
                posture_transition=None,contact=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
