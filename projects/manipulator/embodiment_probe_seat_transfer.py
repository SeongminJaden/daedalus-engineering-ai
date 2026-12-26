"""Evaluate orientation-indexed probe seats on an existing hash-pinned Cartesian request."""
import math

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from . import embodiment_key_tray_dataset as data
from .embodiment_independent_pose_route import solve_seeded

TASK = dict(center_m=[.443,.175,.031], pitch_deg=[0.,15.], position_limit_m=.001,
            orientation_limit_deg=1., payload_kg=.2, fixed_roll_yaw_deg=[0.,0.],
            frame="base", seed="own achieved commissioning release", max_nfev=160)


def evaluate(arm, q, rotation, goal, measure, beam, caps, limits):
    from .embodiment_cartesian_arch_payload import torque

    q = np.asarray(q)
    zero = np.zeros_like(q)
    transform = forward_kinematics(arm,q).tool
    position_error = math.dist(transform[:3,3],goal)
    angle = math.degrees(Rotation.from_matrix(rotation @ transform[:3,:3].T).magnitude())
    tau = torque(arm,q,zero,zero,TASK["payload_kg"])
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm"]
    response = beam.response(arm,beam.section(arm),(q,zero,zero),TASK["payload_kg"],tau,elbow)
    pairs = measure(dict(q_rad=q.tolist(),tick=0))["pairs"]
    checks = dict(position=position_error<=TASK["position_limit_m"],orientation=angle<=TASK["orientation_limit_deg"],
                  joint_limits=bool(arm.within_limits(q,tol=0)),torque=max(map(abs,tau))<=caps["requested_nm"],
                  stress=response["peak_stress_pa"]<=caps["stress_pa"],
                  displacement=response["tip_displacement_m"]<=limits["displacement_limit_m"],
                  nonadjacent_stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
    return dict(q_rad=q.tolist(),position_error_m=position_error,orientation_error_deg=float(angle),
                static_joint_torque_nm=tau.tolist(),stress_pa=response["peak_stress_pa"],
                displacement_m=response["tip_displacement_m"],pairs=pairs,
                checks={k:bool(v) for k,v in checks.items()},eligible=all(checks.values()))


def audit():
    from . import embodiment_key_tray_20tick as sim
    pin = data.dataset.pinned
    root = data.dataset.ROOT
    records = {wall:pin(root/name,sha) for wall,(name,sha) in data.horizon.PINS.items()}
    data.horizon.bind(records)
    model = pin(root/"embodiment-shim-equivariant-sequence-v1.json",sim.MODEL_SOURCE_SHA)["model"]
    seal = data.digest([TASK,data.horizon.PINS,model["sha256"]])
    bc = sim.source.radial.bc
    donor = bc._changed_forearm_length(bc.build_arm(),-.02)
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    cases = {}
    for wall, record in records.items():
        spec = record["receipt"]["body"]
        leg = record["legs"][0]
        release = record["release"]
        arm = sim.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        tool = forward_kinematics(arm,release["q_rad"]).tool_position().tolist()
        goal = TASK["center_m"]
        if (leg["request"] != dict(goal_xyz=goal,tool_xyz=tool) or leg["start"]!=release
                or leg["reason"] is not None or leg["status"]!="passed" or spec["policy_sha256"]!=model["sha256"]
                or spec["task"]["payload_kg"]!=TASK["payload_kg"]
                or sim.source.transfer.wall.properties(arm)["design_sha256"]!=spec["design_sha256"]):
            raise ValueError("Changed approved query, design, payload, or translational policy")
        action = sim.policy.infer(model,tool,goal)
        if action!=leg["policy"] or action["command_m"]!=goal:
            raise ValueError("Frozen position command changed")
        actual = leg["run"]["trace"][-1]["q_rad"]
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        rows = []
        for pitch in TASK["pitch_deg"]:
            rotation = Rotation.from_euler("y",pitch,degrees=True).as_matrix()
            solution = solve_seeded(arm,goal,rotation,release["q_rad"])
            control, candidate = [evaluate(arm,q,rotation,goal,measure,beam,spec["selection_caps"],spec["limits"])
                                  for q in (actual,solution["q_rad"])]
            rows.append(dict(pitch_deg=pitch,xyz_control=control,pose_candidate=candidate,ik=solution))
        cases[wall] = dict(design_sha256=spec["design_sha256"],release_sha256=spec["release_sha256"],
                           source_trace_sha256=leg["run"]["trace_sha256"],policy=action,cases=rows)
    return dict(schema="daedalus.probe_seat_transfer.v1",task=TASK,task_seal=seal,sources=data.horizon.PINS,
                policy_sha256=model["sha256"],model_source_sha256=sim.MODEL_SOURCE_SHA,designs=cases,
                scope="Authored seat orientations at reused reed-switch center. Planner supplies orientation. "
                      "Static endpoint screen; approach, fixture contact and physical alignment unassessed.")


if __name__=="__main__":
    print(data.dataset.prior.encoded(audit()),end="")
