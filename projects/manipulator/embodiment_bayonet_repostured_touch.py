"""Signed-thrust contact trials from the simulated post-transition hold endpoint."""
import json

import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from physics.dynamics.equations import mass_matrix
from . import embodiment_bayonet_posture_transition as transition

governor = transition.choice.governor
parent = governor.parent
source = transition.source
SHA = "39f9dbc61ba500e48df167584f7fb3cbecea32465b56ad7def63ff25611b78d6"
ARCHIVE = transition.ARCHIVE.with_name("embodiment-bayonet-repostured-touch-v1.json")


def release(data):
    motion, hold = data["movement"], data["hold"]
    if not motion["fixture"]["clear"] or not all(motion["run"]["checks"][k] for k in transition.commission.MOTION_GATES):
        return None
    if not hold or not hold["fixture"]["clear"] or not all(hold["run"]["checks"].values()) or not data["handoff"]:
        return None
    movement, settled = (s["run"] for s in (motion,hold))
    for run, ticks in ((movement,64),(settled,16)):
        if source.digest(run["trace"]) != run["trace_sha256"] or run["trace"][-1]["tick"] != ticks:
            raise ValueError("Invalid transition trace")
    state = parent.prefix.state
    if state(movement["trace"][-1]) != state(settled["trace"][0]) or state(settled["trace"][-1]) != data["handoff"]["state"]:
        raise ValueError("Discontinuous achieved contact state")
    return data["handoff"]["state"]


def audit():
    pin = source.radial.previous.pinned
    data = pin(transition.ARCHIVE, SHA)
    previous = pin(governor.ARCHIVE, transition.choice.SHA)
    witness = pin(parent.ARCHIVE, governor.SHA)
    protocol = pin(parent.control.ARCHIVE, parent.CONTROL_SHA)
    state = release(data)
    result = dict(schema="daedalus.bayonet_repostured_touch.v1", sources=[SHA,transition.choice.SHA,governor.SHA,parent.CONTROL_SHA],
                  task_sha256=witness["task_sha256"], identity=data["identity"], blocked_drives=data["blocked_drives"],
                  case=None, status="blocked_transition")
    if state is None:
        return result
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"] != data["identity"]["arm_sha256"]:
        raise ValueError("Different contact assembly")
    q = state["q_rad"]
    normal = np.array(witness["inward_normal"])
    plane = np.array(witness["goal_plane_point_m"])
    jac = position_jacobian(arm,q)
    row = normal @ jac
    payload = protocol["payload_kg"]
    matrix = mass_matrix(arm,q,2700.) + payload * (jac.T @ jac)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    matrix[shoulder,shoulder] += data["identity"]["inertia_kg_m2"]
    tcp = forward_kinematics(arm,q).tool_position()
    contact = dict(initial_signed_depth_m=float(normal @ (tcp-plane)),
                   initial_normal_speed_m_s=float(row @ state["qd_rad_s"]),
                   effective_mass_kg=1/float(row @ np.linalg.solve(matrix,row)),normal_jacobian=row.tolist(),
                   gravity_holding_nm=joint_torques(arm,q,2700.,payload*gravity_vector()).tolist())
    cap = data["limits"]["torque_cap_nm"]
    interval = governor.thrust_interval(contact["gravity_holding_nm"],contact["normal_jacobian"],cap,protocol["command_limit_n"])
    if interval != data["handoff"]["interval"] or contact["initial_signed_depth_m"] != data["hold"]["fixture"]["depth_m"][-1]:
        raise ValueError("Different achieved force bounds or plane distance")
    cases = {}
    for name, baseline in previous["cases"][data["identity"]["drive"]]["conditions"].items():
        old = baseline["run"]
        run = governor.simulate(contact,old["request_n"],protocol,interval)
        if run:
            torque_pass = max(run["peak_joint_torques_nm"]) <= cap
            run.update(torque_pass=torque_pass, raw_task_and_torque_pass=torque_pass and run["raw_force_pass"],
                       governed_task_and_torque_pass=torque_pass and run["torque_limited_force_pass"])
        cases[name] = dict(previous_posture_run_sha256=source.digest(old),prior_raw_task_pass=old["raw_task_and_torque_pass"],run=run)
    result.update(status=interval["status"], case=dict(state=state, state_sha256=source.digest(state),
                  hold_trace_sha256=data["hold"]["run"]["trace_sha256"], normal_world=normal.tolist(), plane_m=plane.tolist(),
                  cap_nm=cap, contact=contact, interval=interval,conditions=cases))
    return result


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
