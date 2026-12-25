"""Endpoint-only signed thrust comparison at one fixed bayonet TCP and world normal."""
from itertools import product
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_bayonet_thrust_governor as governor

parent = governor.parent
source = parent.source
SHA = "78c0b8e8e51b9dc5e186d5e753667342d3de967b69831abbf23c945b1f454668"
ARCHIVE = governor.ARCHIVE.with_name("embodiment-bayonet-posture-choice-v1.json")
OFFSETS = (-.75, 0., .75)
TOLERANCE_M = .0001
REQUEST_N = .75


def audit():
    pin = source.radial.previous.pinned
    previous = pin(governor.ARCHIVE, SHA)
    witness = pin(parent.ARCHIVE, previous["source_sha256"])
    prefix = pin(parent.prefix.ARCHIVE, parent.PREFIX_SHA)
    protocol = pin(parent.control.ARCHIVE, parent.CONTROL_SHA)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40, 80, 3.5))
    measure = parent.prefix.task.parent.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    part, = [k for k,c in previous["cases"].items() if c["interval"]]
    actual = witness["cases"][part]["contact"]
    identity = prefix["cases"][part]["identity"]
    if (source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"]
            or source.digest(actual["start_state"]) != previous["cases"][part]["start_state_sha256"]):
        raise ValueError("Contact start or assembly differs")
    normal = np.asarray(witness["inward_normal"])
    q0 = np.asarray(actual["start_state"]["q_rad"])
    goal = actual["tcp_m"]
    cap = previous["torque_cap_nm"]
    names = [j.name for j in arm.actuated_joints()]
    elbow, wrist = [names.index(j) for j in ("j3_elbow", "j5_wrist_pitch")]
    rows = []
    for de, dw in product(OFFSETS, repeat=2):
        seed = q0.copy()
        seed[elbow] += de
        seed[wrist] += dw
        row = dict(elbow_offset_rad=de, wrist_pitch_offset_rad=dw, seed_rad=seed.tolist(), eligible=False,
                   status="seed_outside_limits", ik=None, geometry=None, load=None, joint_change_rad=None)
        rows.append(row)
        if not arm.within_limits(seed, tol=0.):
            continue
        ik = source.radial.bc.solve_position(arm, goal, seed, TOLERANCE_M, [cap]*6, 70, 2700.)
        q = ik["retarget_q_rad"]
        residual = math.dist(forward_kinematics(arm,q).tool_position(), goal)
        row.update(ik=dict(q_rad=q, residual_m=residual, position_status=ik["position_status"],
                           iterations=ik["iterations_used"]), joint_change_rad=math.dist(q,q0), status="ik_failed")
        if ik["position_status"] != "reached" or residual > TOLERANCE_M or not arm.within_limits(q, tol=0.):
            continue
        pairs = measure(dict(tick=0, q_rad=q))["pairs"]
        if len(pairs) != 10:
            raise ValueError("Incomplete nonadjacent stock screen")
        clear = all(p["status"] == "positive_gap" for p in pairs)
        gravity = joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector()).tolist()
        slopes = (normal @ position_jacobian(arm,q)).tolist()
        bounds = governor.thrust_interval(gravity,slopes,cap,protocol["command_limit_n"])
        capacity = bounds["bounds_n"][1] if bounds["status"] == "available" else None
        eligible = clear and capacity is not None and capacity >= REQUEST_N
        row.update(geometry=dict(clear=clear,pairs=pairs),load=dict(gravity_holding_nm=gravity,slopes=slopes,
                   interval=bounds,capacity_n=capacity,torque_at_request_nm=(np.array(gravity)+np.array(slopes)*REQUEST_N).tolist()),
                   eligible=eligible,status="eligible" if eligible else "static_gates_failed")
        if de == dw == 0 and (q != q0.tolist() or bounds != previous["cases"][part]["interval"]):
            raise ValueError("Achieved-posture control differs")
    eligible_indices = [i for i,r in enumerate(rows) if r["eligible"]]
    chosen = min(eligible_indices,key=lambda i:(rows[i]["joint_change_rad"],i),default=None)
    return dict(schema="daedalus.bayonet_posture_choice.v1",role="exploratory_reused_task",
                sources=[SHA, governor.SHA, parent.PREFIX_SHA, parent.CONTROL_SHA],task_sha256=previous["task_sha256"],
                original_contact_state_sha256=actual["state_sha256"],identity=identity,blocked_drives=[
                    k for k,r in previous["cases"].items() if r["status"] == "blocked_by_prefix"],
                target_m=goal,normal_world=normal.tolist(),request_n=REQUEST_N,tolerance_m=TOLERANCE_M,
                cap_nm=cap,rows=rows,selected_index=chosen,preparation_path=None,contact_tracking=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",", ":"),allow_nan=False))
