"""Check exact clamp equivalence through commissioning before linking derated task episodes."""
import hashlib
import json
import math
from pathlib import Path

from . import embodiment_lateral_rotor_commission as commission
from . import embodiment_bayonet_cap_replay as task

source = commission.source
CHOICE = "embodiment-lateral-commissioned-drive-choice-v1.json"
CHOICE_SHA = "a9cdb22a6e8b926ef26cf6438367ab399d3122d788086737b7cd4c1c2d8d4ab4"
ROTOR_SHA = "d5043a498e85bd917a05fb16a1092525ebdf0aef3116965ad638b6557fa74c9e"
TASK_SHA = "a93e272621d8a3ab8eb3babec61b3600acc13b3e018bbe11efa4471e8f301edb"
MODEL_SHA = "6f3db8d1534f7c5353fac6b7c3c9c7054fa1e9c0084c71eba9521dc2296ef3a6"
ARCHIVE = task.ARCHIVE.with_name("embodiment-bayonet-commissioning-parity-v1.json")


def state(row):
    return {k: row[k] for k in commission.STATE}


def check_phase(phase, expected_start, ticks, old_cap, new_cap):
    trace = phase["trace"]
    if (not 0 < new_cap <= old_cap or phase["trace_sha256"] != source.digest(trace)
            or state(trace[0]) != expected_start or phase["ticks"] != ticks
            or [r["tick"] for r in trace] != list(range(ticks + 1)) or trace[-1]["command"] is not None):
        raise ValueError("Invalid cap, commissioning trace or handoff")
    peak = 0.
    first_change = None
    for tick, row in enumerate(trace[:-1]):
        command = row["command"]
        if not command or any(len(command[k]) != 6 for k in ("requested_nm", "applied_nm")):
            raise ValueError("Missing six-axis command")
        for axis, (requested, applied) in enumerate(zip(command["requested_nm"], command["applied_nm"], strict=True)):
            if not math.isfinite(requested) or min(old_cap, max(-old_cap, requested)) != applied:
                raise ValueError("Archived baseline clamp mismatch")
            peak = max(peak, abs(requested))
            candidate = min(new_cap, max(-new_cap, requested))
            if candidate != applied and first_change is None:
                first_change = dict(tick=tick, axis=axis, requested_nm=requested, candidate_applied_nm=candidate)
    if peak != phase["peak_requested_nm"]:
        raise ValueError("Peak disagrees with trace")
    return dict(trace_sha256=phase["trace_sha256"], reference_sha256=phase["source_reference_sha256"],
                start_sha256=source.digest(expected_start), terminal_sha256=source.digest(state(trace[-1])) if first_change is None else None,
                six_axis_commands=ticks, baseline_peak_nm=peak, margin_nm=new_cap-peak, first_change=first_change,
                equivalent=first_change is None, checks=phase["checks"] if first_change is None else None)


def audit():
    pin = source.radial.previous.pinned
    if hashlib.sha256(Path(commission.__file__).read_bytes()).hexdigest() != MODEL_SHA:
        raise ValueError("Commissioning implementation changed")
    result = pin(task.ARCHIVE, TASK_SHA)
    choice = pin(ARCHIVE.with_name(CHOICE), CHOICE_SHA)
    control = pin(ARCHIVE.with_name("embodiment-lateral-rotor-commission-v1.json"), ROTOR_SHA)
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    prep = pin(ARCHIVE.with_name(name), commission.PINS[name])
    original = prep["cases"]["short"]
    rest = dict(q_rad=original["start_q_rad"], qd_rad_s=[0.]*6, reference_q_rad=original["start_q_rad"])
    old_cap, cap = prep["limits"]["torque_cap_nm"], result["active_cap_nm"]
    if (source.digest(rest) != choice["start_sha256"] or prep["limits"] != result["baseline_limits"]
            or (prep["control_hz"], prep["plant_hz"], prep["payload_kg"], prep["kp"], prep["kd"]) != (32, 256, .125, 36, 12)
            or (old_cap, cap) != (4., 3.5)):
        raise ValueError("Different rest, clocks, load, gains or baseline limits")
    cases = {}
    parts = commission.transfer.prior.sizing.references()
    for drive, case in result["cases"].items():
        ep = choice["candidate"] if drive == "cubemars_ak10_9_v2_kv60" else control
        identity = case["identity"]
        if (identity["drive"] != drive or parts[drive]["ideal_output_rotor_inertia_kg_m2"] != identity["inertia_kg_m2"]
                or identity["arm_sha256"] != original["design_sha256"] or identity["arm_sha256"] != choice["design_sha256"]
                or identity["commissioning_traces"] != [ep[k]["trace_sha256"] for k in ("movement", "hold")]):
            raise ValueError("Different drive, arm or commissioning episode")
        movement = check_phase(ep["movement"], rest, 64, old_cap, cap)
        hold = None
        release = None
        if movement["equivalent"] and all(movement["checks"][k] for k in commission.MOTION_GATES):
            hold = check_phase(ep["hold"], state(ep["movement"]["trace"][-1]), 16, old_cap, cap)
            if hold["equivalent"] and all(hold["checks"].values()):
                release = hold["terminal_sha256"]
        marks = None
        if release:
            if release != identity["start_sha256"] or release != case["marks"][0]["start_state_sha256"]:
                raise ValueError("Derated replay used a different release")
            marks = [dict(status=m["status"], trace_sha256=m["run"]["trace_sha256"] if m["run"] else None)
                     for m in case["marks"]]
        cases[drive] = dict(identity=identity, movement=movement, hold=hold, proven_release_sha256=release,
                            linked_task_marks=marks, full_prefix_pass=case["all_marks_pass"] if release else None)
    return dict(schema="daedalus.bayonet_commissioning_parity.v1", sources=[MODEL_SHA, CHOICE_SHA, ROTOR_SHA, commission.PINS[name], TASK_SHA],
                task_sha256=result["task_sha256"], rest_sha256=source.digest(rest), baseline_cap_nm=old_cap,
                candidate_cap_nm=cap, original_budget_choices=result["original_budget_choices"], cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
