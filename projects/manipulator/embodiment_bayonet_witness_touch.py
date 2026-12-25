"""Fixed-plane guarded touch after two successful torque-limited positioning marks."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from physics.dynamics.equations import mass_matrix
from . import embodiment_tcp_contact_control as control
from . import embodiment_bayonet_commissioning_parity as prefix

source = prefix.source
PREFIX_SHA = "7e078ea5f47aa0b463ff1cc02d19ea3dc248943dab8f4dee46514f1f74005ccf"
CONTROL_SHA = "5496b66401982824866bc70a019e9f290b9cf65bd3476ba03972dfbdcfa5c63d"
ARCHIVE = prefix.ARCHIVE.with_name("embodiment-bayonet-witness-touch-v1.json")


def touch(mass, x, v, request, protocol):
    stiffness, cap = protocol["stiffness_n_m"], protocol["contact_limit_n"]
    target = min(request, protocol["reference_limit_fraction"] * cap)
    h = 1 / protocol["plant_hz"]
    energy = lambda x, v: .5 * (mass * v*v + stiffness * max(x, 0.)**2)
    start_energy = energy(x, v)
    work = 0.
    trip = False
    rows = []
    peak = stiffness * max(x, 0.)
    for tick in range(301):
        force = stiffness * max(x, 0.)
        trip = trip or force >= cap
        thrust = target + protocol["proportional_gain"] * (target-force) - protocol["velocity_gain_ns_m"] * v
        thrust = 0. if trip else min(protocol["command_limit_n"], max(-protocol["command_limit_n"], thrust))
        rows.append(dict(tick=tick, position_m=x, velocity_m_s=v, force_n=force,
                         command_n=thrust if tick < 300 else None, tripped=trip))
        if tick == 300:
            break
        for _ in range(4):
            vm = v + .5*h*(thrust - stiffness*max(x, 0.))/mass
            xm = x + .5*h*v
            work += thrust*h*vm
            x += h*vm
            v += h*(thrust - stiffness*max(xm, 0.))/mass
            peak = max(peak, stiffness*max(0., x))
    tail = [r["force_n"] for r in rows[-51:]]
    def passed(goal):
        return not trip and peak <= cap and max(abs(f-goal) for f in tail) <= protocol["tracking_tolerance_n"]
    return dict(request_n=request, governed_target_n=target, peak_force_n=peak, terminal_force_n=tail[-1],
                raw_force_pass=passed(request), governed_force_pass=passed(target), tripped=trip,
                energy_balance_error_j=energy(x, v)-start_energy-work, samples=rows)


def audit():
    pin = source.radial.previous.pinned
    pre = pin(prefix.ARCHIVE, PREFIX_SHA)
    task = pin(prefix.task.ARCHIVE, prefix.TASK_SHA)
    protocol = pin(control.ARCHIVE, CONTROL_SHA)
    normal = np.array(protocol["inward_unit_normal"])
    plane = task["protocol"]["goal_m"][-1]
    payload = task["protocol"]["payload_kg"]
    if payload != protocol["payload_kg"] or plane != [.457, .183, .026] or (protocol["control_hz"], protocol["plant_hz"]) != (1000, 4000):
        raise ValueError("Contact task or clock mismatch")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40, 80, 3.5))
    cases = {}
    for part, entry in pre["cases"].items():
        case = task["cases"][part]
        if entry["identity"] != case["identity"] or entry["identity"]["arm_sha256"] != source.transfer.wall.properties(arm)["design_sha256"]:
            raise ValueError("Different terminal assembly")
        if not entry["full_prefix_pass"]:
            cases[part] = dict(status="blocked_by_prefix", prefix_marks=entry["linked_task_marks"], contact=None)
            continue
        run = case["marks"][-1]["run"]
        if source.digest(run["trace"]) != entry["linked_task_marks"][-1]["trace_sha256"] or not run["passed"]:
            raise ValueError("Invalid terminal trace")
        state = prefix.state(run["trace"][-1])
        q, v = state["q_rad"], state["qd_rad_s"]
        tcp = forward_kinematics(arm, q).tool_position()
        jac = position_jacobian(arm, q)
        row = normal @ jac
        matrix = mass_matrix(arm, q, 2700.) + payload * (jac.T @ jac)
        shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
        matrix[shoulder, shoulder] += entry["identity"]["inertia_kg_m2"]
        mass = 1 / float(row @ np.linalg.solve(matrix, row))
        x0, speed = float(normal @ (tcp-plane)), float(row @ v)
        gravity = joint_torques(arm, q, 2700., payload * gravity_vector())
        conditions = {}
        for label, request in (("nominal", .75), ("overload", 2.)):
            result = touch(mass, x0, speed, request, protocol)
            torques = [gravity + row * r["command_n"] for r in result["samples"] if r["command_n"] is not None]
            peak = np.max(np.abs(torques), axis=0)
            within_cap = bool(max(peak) <= pre["candidate_cap_nm"])
            conditions[label] = dict(result, peak_absolute_joint_torque_nm=peak.tolist(), torque_screen_pass=within_cap,
                                     raw_task_and_torque_pass=result["raw_force_pass"] and within_cap)
        cases[part] = dict(status="assessed", prefix_marks=entry["linked_task_marks"], contact=dict(
            start_state=state, state_sha256=source.digest(state), tcp_m=tcp.tolist(), normal_jacobian=row.tolist(),
            initial_signed_depth_m=x0, initial_normal_speed_m_s=speed, effective_mass_kg=mass,
            gravity_holding_nm=gravity.tolist(), conditions=conditions))
    return dict(schema="daedalus.bayonet_witness_touch.v1", sources=[PREFIX_SHA, prefix.TASK_SHA, CONTROL_SHA],
                goal_plane_point_m=plane, inward_normal=normal.tolist(), torque_cap_nm=pre["candidate_cap_nm"],
                task_sha256=pre["task_sha256"], conditions_are_paired_alternatives=True, cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
