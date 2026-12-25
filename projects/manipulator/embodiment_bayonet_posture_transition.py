"""Derated free-space transition to the selected redundant contact posture."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_lateral_rotor_commission as commission
from . import embodiment_bayonet_posture_choice as choice

source = choice.source
SHA = "28b3d63085024fee106710aca0f0390fffe82609025b094de91cc73f7ea6a32e"
ARCHIVE = choice.ARCHIVE.with_name("embodiment-bayonet-posture-transition-v1.json")


def plane_screen(arm, trace, plane, normal):
    depths = [float(np.dot(normal, forward_kinematics(arm,r["q_rad"]).tool_position()-plane)) for r in trace]
    crossed = [i for i,x in enumerate(depths) if x > 0.]
    return dict(depth_m=depths, first_positive_tick=crossed[0] if crossed else None,
                maximum_depth_m=max(depths), clear=not crossed)


def audit():
    pin = source.radial.previous.pinned
    selected = pin(choice.ARCHIVE, SHA)
    parent = choice.parent
    witness = pin(parent.ARCHIVE, choice.governor.SHA)
    prefix = pin(parent.prefix.ARCHIVE, parent.PREFIX_SHA)
    prep_name = "embodiment-arch-commissioning-dynamics-v1.json"
    prep_sha = commission.PINS[prep_name]
    protocol = pin(ARCHIVE.with_name(prep_name), prep_sha)
    identity = selected["identity"]
    part = identity["drive"]
    state = witness["cases"][part]["contact"]["start_state"]
    goal = selected["target_m"]
    index = selected["selected_index"]
    if index is None or not selected["rows"][index]["eligible"]:
        raise ValueError("No selected endpoint")
    q_end = selected["rows"][index]["ik"]["q_rad"]
    if (source.digest(state) != selected["original_contact_state_sha256"] or
            identity != prefix["cases"][part]["identity"] or not prefix["cases"][part]["full_prefix_pass"]
            or prefix["task_sha256"] != selected["task_sha256"] or witness["task_sha256"] != selected["task_sha256"]
            or selected["cap_nm"] != prefix["candidate_cap_nm"]):
        raise ValueError("Different achieved state, task, drive or cap")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"]:
        raise ValueError("Arm identity mismatch")
    measure = commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    protocol = dict(protocol, limits=dict(protocol["limits"], torque_cap_nm=selected["cap_nm"]))
    normal = np.asarray(witness["inward_normal"])
    plane = np.asarray(witness["goal_plane_point_m"])

    def phase(start, ticks):
        run = commission.phase(arm,measure,start,q_end,goal,ticks,identity["inertia_kg_m2"],protocol)
        if parent.prefix.state(run["trace"][0]) != start or source.digest(run["trace"]) != run["trace_sha256"]:
            raise ValueError("Initial state or simulated trace mismatch")
        return dict(run=run, fixture=plane_screen(arm,run["trace"],plane,normal))

    motion = phase(state,64)
    move_ok = motion["fixture"]["clear"] and all(motion["run"]["checks"][k] for k in commission.MOTION_GATES)
    hold = phase(parent.prefix.state(motion["run"]["trace"][-1]),16) if move_ok else None
    handoff = None
    if hold and hold["fixture"]["clear"] and all(hold["run"]["checks"].values()):
        actual = parent.prefix.state(hold["run"]["trace"][-1])
        q = actual["q_rad"]
        g = joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector()).tolist()
        j = (normal @ position_jacobian(arm,q)).tolist()
        interval = choice.governor.thrust_interval(g,j,selected["cap_nm"],3.)
        handoff = dict(state=actual, interval=interval, stationary_force_screen=interval["status"]=="available"
                       and interval["bounds_n"][1] >= selected["request_n"])
    return dict(schema="daedalus.bayonet_posture_transition.v1",sources=[SHA,choice.governor.SHA,parent.PREFIX_SHA,prep_sha],
                start_sha256=source.digest(state),identity=identity,target_q_rad=q_end,target_tcp_m=goal,
                schedule=dict(control_hz=32,plant_hz=256,movement_ticks=64,conditional_hold_ticks=16),
                limits=protocol["limits"],joint_limit_rad=protocol["joint_endpoint_limit_rad"],
                speed_limit_rad_s=protocol["terminal_speed_limit_rad_s"],movement=motion,hold=hold,
                handoff=handoff,contact_tracking=None,blocked_drives=selected["blocked_drives"])


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",", ":"),allow_nan=False))
