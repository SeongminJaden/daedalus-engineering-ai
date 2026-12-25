"""Six-joint overload continuation with a current-posture torque governor and unilateral spring."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_lateral_rotor_replay as rotor
from . import embodiment_bayonet_contact_joint_drift as drift

touch = drift.touch
SHA = "fd531e347df0b995f43f25890fca1a1fb97ad9b645bc309e8fb5a9a04bd5ecc0"
ARCHIVE = drift.ARCHIVE.with_name("embodiment-bayonet-coupled-contact-v1.json")


def surface(arm,q,normal,plane,stiffness):
    depth = float(normal @ (forward_kinematics(arm,q).tool_position()-plane))
    row = normal @ position_jacobian(arm,q)
    return depth, row, stiffness*max(0.,depth)


def audit():
    pin = touch.source.radial.previous.pinned
    prior = pin(drift.ARCHIVE,SHA)
    baseline = pin(touch.ARCHIVE,drift.SHA)
    case = baseline["case"]
    protocol = pin(touch.parent.control.ARCHIVE,touch.parent.CONTROL_SHA)
    old = case["conditions"]["overload"]["run"]
    if (touch.source.digest(old["samples"]) != prior["cases"]["overload"]["source_samples_sha256"]
            or prior["identity"] != baseline["identity"] or touch.source.digest(case["state"]) != prior["state_sha256"]
            or protocol["payload_kg"] != rotor.loaded.MASS):
        raise ValueError("Different request, model, payload or achieved release")
    donor = touch.source.radial.bc._changed_forearm_length(touch.source.radial.bc.build_arm(),-.02)
    arm = touch.source.transfer.wall.section_arm(donor,(40,80,3.5))
    if touch.source.transfer.wall.properties(arm)["design_sha256"] != prior["identity"]["arm_sha256"]:
        raise ValueError("Different arm assembly")
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    solve = rotor.plant(shoulder,prior["identity"]["inertia_kg_m2"])
    normal, plane = np.asarray(case["normal_world"]),np.asarray(case["plane_m"])
    q,v = map(np.asarray,(case["state"]["q_rad"],case["state"]["qd_rad_s"]))
    cap, stiffness = case["cap_nm"], protocol["stiffness_n_m"]
    rows, stage_forces = [], []
    def acceleration(arm,q,v,motor,density):
        _, row, force = surface(arm,q,normal,plane,stiffness)
        stage_forces.append(force)
        return solve(arm,q,v,motor-row*force,density)
    dt = 1/protocol["control_hz"]
    status = "completed"
    tripped = False
    for tick in range(301):
        depth, row, force = surface(arm,q,normal,plane,stiffness)
        speed = float(row@v)
        record = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),depth_m=depth,normal_speed_m_s=speed,
                      force_n=force,command=None)
        rows.append(record)
        tripped = tripped or force >= protocol["contact_limit_n"]
        if tick == 300:
            break
        g = joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector())
        interval = touch.governor.thrust_interval(g.tolist(),row.tolist(),cap,protocol["command_limit_n"])
        if interval["status"] != "available":
            status = interval["status"]
            break
        lo,hi = interval["bounds_n"]
        target = min(old["original_guarded_target_n"],hi)
        demand = target+protocol["proportional_gain"]*(target-force)-protocol["velocity_gain_ns_m"]*speed
        thrust = 0. if tripped else min(hi,max(lo,demand))
        requested = g+row*thrust
        applied = np.clip(requested,-cap,cap)
        record["command"] = dict(thrust_n=thrust,target_n=target,interval_n=[lo,hi],requested_nm=requested.tolist(),
                                 applied_nm=applied.tolist())
        q,v = rotor.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,dt,plant_acceleration=acceleration)
        if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
            status="nonfinite_or_joint_limit"
            break
    complete = status=="completed" and rows[-1]["tick"]==300
    peak = max(stage_forces+[r["force_n"] for r in rows])
    commands = [r["command"] for r in rows if r["command"]]
    # Use each outgoing command's target and the final command's target at the terminal observation.
    tail = rows[-51:]
    def force_pass(target):
        return (complete and not tripped and peak<=protocol["contact_limit_n"] and all(
            abs(r["force_n"]-target(r)) <= protocol["tracking_tolerance_n"] for r in tail))
    return dict(schema="daedalus.bayonet_coupled_contact.v1",sources=[SHA,drift.SHA,touch.parent.CONTROL_SHA],
                identity=prior["identity"],state_sha256=case["state_sha256"],task_sha256=prior["task_sha256"],
                blocked_drives=prior["blocked_drives"],condition="overload",request_n=old["request_n"],
                original_guarded_target_n=old["original_guarded_target_n"],control_hz=1000,plant_hz=1000,
                status=status,tripped=tripped,raw_pass=force_pass(lambda _:old["request_n"]),
                original_guarded_pass=force_pass(lambda _:old["original_guarded_target_n"]),
                adaptive_target_pass=force_pass(lambda r:(r["command"] or commands[-1])["target_n"]),
                peak_sampled_force_n=peak,applied_peak_nm=max((max(map(abs,c["applied_nm"])) for c in commands),default=None),
                requested_peak_nm=max((max(map(abs,c["requested_nm"])) for c in commands),default=None),
                terminal_force_n=rows[-1]["force_n"] if complete else None,
                trace_sha256=touch.source.digest(rows),trace=rows,stock_and_beam=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
