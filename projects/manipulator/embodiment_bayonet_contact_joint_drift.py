"""Evaluate the frozen contact map along one explicit joint-space tangent reconstruction."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from physics.dynamics.equations import mass_matrix
from . import embodiment_bayonet_repostured_touch as touch

SHA = "6e41472d23212b7417fd287fa714f42d58b081ee6f0e69c455a7bb34422d1bbc"
ARCHIVE = touch.ARCHIVE.with_name("embodiment-bayonet-contact-joint-drift-v1.json")


def audit():
    pin = touch.source.radial.previous.pinned
    previous = pin(touch.ARCHIVE, SHA)
    protocol = pin(touch.parent.control.ARCHIVE,touch.parent.CONTROL_SHA)
    case = previous["case"]
    result = dict(schema="daedalus.bayonet_contact_joint_drift.v1",source_sha256=SHA,task_sha256=previous["task_sha256"],
                  identity=previous["identity"],blocked_drives=previous["blocked_drives"],cases=None)
    if not case:
        return result
    donor = touch.source.radial.bc._changed_forearm_length(touch.source.radial.bc.build_arm(),-.02)
    arm = touch.source.transfer.wall.section_arm(donor,(40,80,3.5))
    if touch.source.transfer.wall.properties(arm)["design_sha256"] != previous["identity"]["arm_sha256"]:
        raise ValueError("Different assembly")
    normal, plane = np.array(case["normal_world"]),np.array(case["plane_m"])
    q0,v0 = (np.array(case["state"][k]) for k in ("q_rad","qd_rad_s"))
    jac = position_jacobian(arm,q0)
    row = normal @ jac
    matrix = mass_matrix(arm,q0,2700.) + protocol["payload_kg"]*(jac.T@jac)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    matrix[shoulder,shoulder] += previous["identity"]["inertia_kg_m2"]
    response = np.linalg.solve(matrix,row)
    mobility = float(row @ response)
    if 1/mobility != case["contact"]["effective_mass_kg"] or touch.source.digest(case["state"]) != case["state_sha256"]:
        raise ValueError("Effective mass or handoff mismatch")
    direction = response/mobility
    residual_v = v0 - direction*(row@v0)
    gravity = protocol["payload_kg"]*gravity_vector()
    result.update(state_sha256=case["state_sha256"],joint_direction_rad_per_m=direction.tolist(),
                  carried_null_velocity_rad_s=residual_v.tolist(),cases={})
    for name, condition in case["conditions"].items():
        run = condition["run"]
        if run is None:
            result["cases"][name] = None
            continue
        rows = []
        for sample in run["samples"]:
            t = sample["tick"]/protocol["control_hz"]
            q = q0 + direction*(sample["position_m"]-case["contact"]["initial_signed_depth_m"]) + residual_v*t
            tcp = forward_kinematics(arm,q).tool_position()
            depth = float(normal@(tcp-plane))
            thrust = sample["command_n"]
            g = joint_torques(arm,q,2700.,gravity)
            j = normal@position_jacobian(arm,q)
            torque = g+j*thrust if thrust is not None else None
            rows.append(dict(tick=sample["tick"],q_rad=q.tolist(),within_limits=bool(arm.within_limits(q,tol=0.)),
                             depth_error_m=depth-sample["position_m"],recomputed_spring_force_n=protocol["stiffness_n_m"]*max(0.,depth),
                             recomputed_torques_nm=torque.tolist() if torque is not None else None))
        peaks = [(max(map(abs,r["recomputed_torques_nm"])),r["tick"]) for r in rows if r["recomputed_torques_nm"] is not None]
        peak,tick = max(peaks,key=lambda pair:pair[0])
        exceeding = [t for p,t in peaks if p>case["cap_nm"]]
        forces = [r["recomputed_spring_force_n"] for r in rows]
        def force_screen(target):
            return (max(forces) <= protocol["contact_limit_n"]
                    and max(abs(f-target) for f in forces[-51:]) <= protocol["tracking_tolerance_n"])
        result["cases"][name] = dict(geometric_raw_force_screen=force_screen(run["request_n"]),
            geometric_limited_force_screen=force_screen(run["torque_limited_target_n"]),source_samples_sha256=touch.source.digest(run["samples"]),
            raw_force_pass_in_parent=run["raw_force_pass"],cap_nm=case["cap_nm"],peak_absolute_torque_nm=peak,
            peak_tick=tick,torque_margin_nm=case["cap_nm"]-peak,over_cap_ticks=len(exceeding),
            first_over_cap_tick=next(iter(exceeding),None),all_within_joint_limits=all(r["within_limits"] for r in rows),
            max_joint_excursion_rad=max(float(np.max(np.abs(np.asarray(r["q_rad"])-q0))) for r in rows),
            max_abs_depth_error_m=max(abs(r["depth_error_m"]) for r in rows),rows=rows)
    return result


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
