"""Bound normal thrust and equilibrium force using the terminal signed joint torque map."""
import json
import math

from . import embodiment_bayonet_witness_touch as parent

SHA = "84740bb0ceb04da1038e1ccdf83febd1882cc78382a75d56b21b4c70a7af000d"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bayonet-thrust-governor-v1.json")


def thrust_interval(gravity, slopes, cap, command_limit):
    if (len(gravity) != len(slopes) or not gravity or not all(math.isfinite(x) for x in (*gravity, *slopes, cap, command_limit))
            or cap <= 0 or command_limit <= 0):
        raise ValueError("Expected finite joint data and positive limits")
    lo, hi = -command_limit, command_limit
    constraints = []
    for axis, (g, j) in enumerate(zip(gravity, slopes, strict=True)):
        bounds = sorted(((-cap-g)/j, (cap-g)/j)) if j else None
        constraints.append(dict(axis=axis, bounds_n=bounds, zero_thrust_within=abs(g) <= cap))
        if bounds:
            lo, hi = max(lo, bounds[0]), min(hi, bounds[1])
        elif abs(g) > cap:
            return dict(status="empty_interval", bounds_n=None, constraints=constraints)
    if lo > hi:
        status = "empty_interval"
    elif not lo <= 0 <= hi:
        status = "zero_thrust_hold_infeasible"
    elif hi == 0:
        status = "no_positive_thrust"
    else:
        status = "available"
    return dict(status=status, bounds_n=[lo, hi] if lo <= hi else None, constraints=constraints)


def simulate(contact, request, protocol, interval):
    if interval["status"] != "available":
        return None
    lo, hi = interval["bounds_n"]
    force_target = min(request, protocol["reference_limit_fraction"] * protocol["contact_limit_n"])
    target = min(force_target, hi)
    stiffness, mass = protocol["stiffness_n_m"], contact["effective_mass_kg"]
    x, v = contact["initial_signed_depth_m"], contact["initial_normal_speed_m_s"]
    h = 1 / protocol["plant_hz"]
    peak = stiffness * max(x, 0.)
    tripped = False
    samples = []
    for tick in range(301):
        force = stiffness * max(x, 0.)
        tripped = tripped or force >= protocol["contact_limit_n"]
        raw = target + protocol["proportional_gain"]*(target-force) - protocol["velocity_gain_ns_m"]*v
        command = 0. if tripped else min(hi, max(lo, raw))
        samples.append(dict(tick=tick, position_m=x, velocity_m_s=v, force_n=force,
                            command_n=command if tick < 300 else None, tripped=tripped))
        if tick == 300:
            break
        for _ in range(4):
            vm = v + .5*h*(command-stiffness*max(0., x))/mass
            xm = x + .5*h*v
            x += h*vm
            v += h*(command-stiffness*max(0., xm))/mass
            peak = max(peak, stiffness*max(0., x))
    tail = [s["force_n"] for s in samples[-51:]]
    gravity, slopes = contact["gravity_holding_nm"], contact["normal_jacobian"]
    joint_peaks = [max(abs(g+j*s["command_n"]) for s in samples[:-1]) for g,j in zip(gravity, slopes, strict=True)]
    def passed(goal):
        return (not tripped and peak <= protocol["contact_limit_n"]
                and max(abs(f-goal) for f in tail) <= protocol["tracking_tolerance_n"])
    return dict(request_n=request, original_guarded_target_n=force_target, torque_limited_target_n=target,
                raw_force_pass=passed(request), original_guarded_force_pass=passed(force_target),
                torque_limited_force_pass=passed(target), peak_force_n=peak, terminal_force_n=tail[-1],
                tripped=tripped, peak_joint_torques_nm=joint_peaks, samples=samples)


def audit():
    pin = parent.source.radial.previous.pinned
    previous = pin(parent.ARCHIVE, SHA)
    protocol = pin(parent.control.ARCHIVE, parent.CONTROL_SHA)
    cap = previous["torque_cap_nm"]
    cases = {}
    for drive, row in previous["cases"].items():
        contact = row["contact"]
        case = dict(prefix=row["prefix_marks"], status=row["status"], interval=None, conditions=None)
        cases[drive] = case
        if contact is None:
            continue
        if contact["state_sha256"] != parent.source.digest(contact["start_state"]):
            raise ValueError("Contact handoff differs")
        interval = thrust_interval(contact["gravity_holding_nm"], contact["normal_jacobian"], cap, protocol["command_limit_n"])
        case.update(interval=interval, status=interval["status"], start_state_sha256=contact["state_sha256"], conditions={})
        for name, old in contact["conditions"].items():
            run = simulate(contact, old["request_n"], protocol, interval)
            if run:
                run["torque_pass"] = max(run["peak_joint_torques_nm"]) <= cap
                run["raw_task_and_torque_pass"] = run["raw_force_pass"] and run["torque_pass"]
                run["governed_task_and_torque_pass"] = run["torque_limited_force_pass"] and run["torque_pass"]
            case["conditions"][name] = dict(baseline_sample_sha256=parent.source.digest(old["samples"]),
                                            baseline_torque_peak_nm=max(old["peak_absolute_joint_torque_nm"]), run=run)
    return dict(schema="daedalus.bayonet_thrust_governor.v1", source_sha256=SHA, control_sha256=parent.CONTROL_SHA,
                task_sha256=previous["task_sha256"], torque_cap_nm=cap, cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
