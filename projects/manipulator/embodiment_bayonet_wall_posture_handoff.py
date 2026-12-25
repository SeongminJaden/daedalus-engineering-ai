"""Revalidate the registered contact posture and transfer to it from the 4 mm placement release."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_bayonet_second_posture_replay as positioning
from . import embodiment_bayonet_posture_transition as transfer

source = positioning.source
SHA = "072a2f8e0cfba3e4f6d0d23fc268a46ac83e06cb93b8d6dbccf72ae9d98a3b25"
ARCHIVE = positioning.ARCHIVE.with_name("embodiment-bayonet-wall-posture-handoff-v1.json")


def release(data):
    if not data["passed"] or not all(data["gates"].values()):
        return None
    run = data["run"]
    if (run["trace_sha256"] != source.digest(run["trace"]) or run["trace"][-1]["tick"] != 48
            or data["placement_release"] != transfer.choice.parent.prefix.state(run["trace"][-1])
            or data["deadline_s"] != 7.5):
        raise ValueError("Invalid achieved placement release")
    return data["placement_release"]


def audit():
    pin = source.radial.previous.pinned
    prior = pin(positioning.ARCHIVE,SHA)
    start = release(prior)
    choice = pin(transfer.choice.ARCHIVE,transfer.SHA)
    witness = pin(transfer.choice.parent.ARCHIVE,transfer.choice.governor.SHA)
    q_end = choice["rows"][choice["selected_index"]]["ik"]["q_rad"]
    limits = prior["limits"]
    plane,normal = map(np.asarray,(witness["goal_plane_point_m"],witness["inward_normal"]))
    identity = prior["identity"]
    if (prior["task_sha256"] != choice["task_sha256"] or prior["task_sha256"] != witness["task_sha256"]
            or choice["identity"]["drive"] != identity["drive"] or choice["cap_nm"] != limits["torque_cap_nm"]
            or prior["decision"]["command_m"] != plane.tolist()):
        raise ValueError("Different fixture, task, torque cap or drive")
    report = dict(schema="daedalus.bayonet_wall_posture_handoff.v1",positioning_sha256=SHA,
                  posture_sha256=transfer.SHA,witness_sha256=transfer.choice.governor.SHA,task_sha256=prior["task_sha256"],
                  identity=identity,limits=limits,plane_m=plane.tolist(),normal=normal.tolist(),endpoint_q_rad=q_end,
                  source_trace_sha256=prior["run"]["trace_sha256"],start=start,endpoint=None,
                  movement=None,hold=None,handoff=None,contact=None,status="blocked_positioning")
    if start is None:
        return report
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    thin = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if (source.transfer.wall.properties(arm)["design_sha256"] != identity["arm_sha256"]
            or source.transfer.wall.properties(thin)["design_sha256"] != choice["identity"]["arm_sha256"]
            or not np.array_equal(forward_kinematics(thin,q_end).tool,forward_kinematics(arm,q_end).tool)):
        raise ValueError("Invalid kinematic endpoint transfer")
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = dict(pin(ARCHIVE.with_name(name),transfer.commission.PINS[name]),limits=limits)
    ctrl = transfer.choice.parent
    contact_protocol = pin(ctrl.control.ARCHIVE,ctrl.CONTROL_SHA)
    if protocol["payload_kg"] != contact_protocol["payload_kg"] or protocol["payload_kg"] != .125:
        raise ValueError("Different contact or movement payload")
    measure = transfer.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)

    def capacity(q):
        gravity = joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector()).tolist()
        slopes = (normal @ position_jacobian(arm,q)).tolist()
        bounds = transfer.choice.governor.thrust_interval(gravity,slopes,limits["torque_cap_nm"],contact_protocol["command_limit_n"])
        return dict(gravity_nm=gravity,slopes_m=slopes,interval=bounds,nominal_pass=bounds["status"]=="available"
                    and bounds["bounds_n"][1]>=choice["request_n"])

    def phase(state,ticks):
        run = transfer.commission.phase(arm,measure,state,q_end,plane.tolist(),ticks,identity["inertia_kg_m2"],protocol)
        if source.digest(run["trace"])!=run["trace_sha256"] or ctrl.prefix.state(run["trace"][0])!=state:
            raise ValueError("Discontinuous transfer trace")
        return dict(run=run,fixture=transfer.plane_screen(arm,run["trace"],plane,normal))

    tcp = forward_kinematics(arm,q_end).tool_position()
    stock = measure(dict(tick=0,q_rad=q_end))["pairs"]
    force = capacity(q_end)
    checks = dict(travel=bool(arm.within_limits(q_end,tol=0)),tracking=math.dist(tcp,plane)<=limits["goal_limit_m"],
                  approach_side=float(normal@(tcp-plane))<=0,
                  stock=len(stock)==10 and all(p["status"]=="positive_gap" for p in stock),nominal_force=force["nominal_pass"])
    report.update(endpoint=dict(tcp_m=tcp.tolist(),checks=checks,pairs=stock,force=force),status="blocked_static_endpoint")
    if not all(checks.values()):
        return report
    move = phase(start,64)
    report.update(movement=move,status="failed_movement")
    if not move["fixture"]["clear"] or not all(move["run"]["checks"][g] for g in transfer.commission.MOTION_GATES):
        return report
    hold = phase(ctrl.prefix.state(move["run"]["trace"][-1]),16)
    report.update(hold=hold,status="failed_hold")
    if not hold["fixture"]["clear"] or not all(hold["run"]["checks"].values()):
        return report
    actual = ctrl.prefix.state(hold["run"]["trace"][-1])
    actual_force = capacity(actual["q_rad"])
    report.update(status="released" if actual_force["nominal_pass"] else "insufficient_static_thrust",
                  handoff=dict(state=actual,force=actual_force) if actual_force["nominal_pass"] else None,
                  achieved_force=actual_force)
    return report


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
