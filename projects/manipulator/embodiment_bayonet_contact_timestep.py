"""Compare two midpoint timesteps under the same 1 kHz achieved-state contact controller."""
import json
import numpy as np
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_lateral_rotor_replay as rotor
from . import embodiment_bayonet_coupled_contact as parent

SHA = "01f8f080604a442118869d26056eede4fd6da456c874ab02f736c24c9c05bcf0"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bayonet-contact-timestep-v1.json")
source = parent.touch.source


def replay(arm, case, identity, protocol, force_ceiling, substeps):
    if substeps not in (1, 2):
        raise ValueError("Unregistered plant subdivision")
    q,v = map(np.asarray,(case["state"]["q_rad"],case["state"]["qd_rad_s"]))
    normal, plane = map(np.asarray,(case["normal_world"],case["plane_m"]))
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    solve = rotor.plant(shoulder,identity["inertia_kg_m2"])
    cap = case["cap_nm"]
    dt = 1/(protocol["control_hz"]*substeps)
    tripped, status, peak = False,"completed",0.
    trace = []

    def acceleration(arm, pos, vel, motor, density):
        nonlocal peak
        _, row, force = parent.surface(arm,pos,normal,plane,protocol["stiffness_n_m"])
        peak = max(peak,force)
        return solve(arm,pos,vel,motor-row*force,density)

    for tick in range(301):
        depth,row,force = parent.surface(arm,q,normal,plane,protocol["stiffness_n_m"])
        peak = max(peak,force)
        tripped = tripped or force >= protocol["contact_limit_n"]
        speed = float(row@v)
        trace.append(dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),depth_m=depth,
                          normal_speed_m_s=speed,force_n=force,command=None))
        if tick==300:
            break
        g = joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector())
        bounds = parent.touch.governor.thrust_interval(g.tolist(),row.tolist(),cap,protocol["command_limit_n"])
        if bounds["status"] != "available":
            status = bounds["status"]
            break
        lo,hi = bounds["bounds_n"]
        target = min(force_ceiling,hi)
        demand = target+protocol["proportional_gain"]*(target-force)-protocol["velocity_gain_ns_m"]*speed
        thrust = 0. if tripped else min(hi,max(lo,demand))
        requested = g+row*thrust
        applied = np.clip(requested,-cap,cap)
        trace[-1]["command"] = dict(thrust_n=thrust,target_n=target,interval_n=[lo,hi],requested_nm=requested.tolist(),applied_nm=applied.tolist())
        for _ in range(substeps):
            q,v = rotor.loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,dt,plant_acceleration=acceleration)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                status = "nonfinite_or_joint_limit"
                break
        if status != "completed":
            break
    commands = [r["command"] for r in trace if r["command"]]
    complete = status=="completed" and len(trace)==301
    def force_pass(target):
        return complete and not tripped and peak<=protocol["contact_limit_n"] and all(
            abs(r["force_n"]-target(r))<=protocol["tracking_tolerance_n"] for r in trace[-51:])
    return dict(trace=trace,trace_sha256=source.digest(trace),status=status,tripped=tripped,peak_sampled_force_n=peak,
                terminal_force_n=trace[-1]["force_n"] if complete else None,
                applied_peak_nm=max((max(map(abs,c["applied_nm"])) for c in commands),default=None),
                requested_peak_nm=max((max(map(abs,c["requested_nm"])) for c in commands),default=None),
                raw_pass=force_pass(lambda _:2.),original_guarded_pass=force_pass(lambda _:force_ceiling),
                adaptive_target_pass=force_pass(lambda r:(r["command"] or commands[-1])["target_n"]))


def audit():
    pin = source.radial.previous.pinned
    original = pin(parent.ARCHIVE,SHA)
    release = pin(parent.touch.ARCHIVE,parent.drift.SHA)
    protocol = pin(parent.touch.parent.control.ARCHIVE,parent.touch.parent.CONTROL_SHA)
    if (original["identity"] != release["identity"] or original["state_sha256"] != release["case"]["state_sha256"]
            or original["plant_hz"] != original["control_hz"] or original["control_hz"] != 1000 or original["request_n"] != 2.):
        raise ValueError("Changed drive, clock, handoff or overload")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    args = (arm,release["case"],original["identity"],protocol,original["original_guarded_target_n"])
    baseline = replay(*args,1)
    if any(v != original[k] for k,v in baseline.items()):
        raise ValueError("Original full trace or outcome failed exact reproduction")
    refined = replay(*args,2)
    paired = list(zip(baseline["trace"], refined["trace"]))
    if any(a["tick"]!=b["tick"] for a,b in paired):
        raise ValueError("Controller sample clock mismatch")
    def maximum(key,command=False):
        pairs = [(a["command"],b["command"]) for a,b in paired if a["command"] and b["command"]] if command else paired
        return max((float(np.max(np.abs(np.subtract(a[key],b[key])))) for a,b in pairs),default=None)
    return dict(schema="daedalus.bayonet_contact_timestep.v1",source_sha256=SHA,baseline_trace_sha256=baseline["trace_sha256"],
                state_sha256=original["state_sha256"],identity=original["identity"],task_sha256=original["task_sha256"],
                blocked_drives=original["blocked_drives"],control_hz=1000,plant_hz=[1000,2000],
                paired_controller_samples=len(paired),max_force_change_n=maximum("force_n"),max_q_change_rad=maximum("q_rad"),
                max_qd_change_rad_s=maximum("qd_rad_s"),max_applied_torque_change_nm=maximum("applied_nm",True),
                baseline={k:v for k,v in baseline.items() if k!="trace"},refined=refined)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
