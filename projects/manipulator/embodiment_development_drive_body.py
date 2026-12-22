"""Sensitivity to parent-carried point masses located at the six joint origins."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, position_jacobian
from . import embodiment_development_drive_feedback as drive
from .drive_mount_gravity import _payload_point_acceleration

screen = drive.fixed.screen
plant = drive.plant


def point_terms(arm, q, v, masses):
    """Sum joint-space inertia, holding torque and J.T m Jdot v at joint origins."""
    joints = arm.actuated_joints()
    names = [j.name for j in joints]
    if (len(masses) != len(joints) or any(j.type.value != "revolute" for j in joints)
            or any(j.parent != (joints[i-1].child if i else None) for i, j in enumerate(joints))):
        raise ValueError("Expected registered serial revolute chain")
    pose = forward_kinematics(arm, q)
    n = len(joints)
    mat, gravity, bias = np.zeros((n, n)), np.zeros(n), np.zeros(n)
    for i, joint in enumerate(joints):
        if joint.parent is None or masses[i] == 0:
            continue
        point = pose.joint_origins[joint.name]
        jac = position_jacobian(arm, q, point_world=point, link_name=joint.parent)
        acc = _payload_point_acceleration(pose, names[:i], point, v[:i], np.zeros(i))
        mat += masses[i] * (jac.T @ jac)
        gravity -= jac.T @ (masses[i] * gravity_vector())
        bias += jac.T @ (masses[i] * acc)
    return mat, gravity, bias


def body_solver(masses):
    masses = np.array(masses, dtype=float)
    if masses.shape != (6,) or not np.isfinite(masses).all() or np.any(masses < 0):
        raise ValueError("Expected six finite nonnegative body masses")

    def solve(arm, q, v, tau, density):
        pm, pg, pv = plant.terms(arm, q, v, .25)
        extra, gravity, velocity = point_terms(arm, q, v, masses)
        mat = plant.mass_matrix(arm, q, density) + pm + extra
        bias = plant.coriolis_matrix(arm, q, v, density) @ v + plant.gravity_torques(arm, q, density) + pg + pv
        return np.linalg.solve(mat, tau - (bias + gravity + velocity))
    return solve


def evaluate(case, refs, old, catalog):
    model = drive.baseline.prior.prior.model
    arm = drive.baseline.prior.replay.screen.section_arm(model._changed_forearm_length(model.build_arm(), -.02),
                                                          (50, 70, case["wall_mm"]))
    if (drive._digest(arm.model_dump(mode="json")) != case["design_sha256"]
            or drive._digest(refs) != case["reference_sha256"] or drive._digest(old) != case["source_run_sha256"]):
        raise ValueError("Unverified design, reference or baseline")
    parts = {part["id"]: part["mass_kg"] for part in catalog}
    def mass(key):
        return sum(parts[item] for item in key.split("/"))
    runs = {}
    for label in ("zero", "minimum", "maximum"):
        pairs = []
        if label != "zero":
            for joint in case["joints"]:
                choices = sorted(joint["scalar_catalog_checks"]["passing"], key=lambda key: (mass(key), key))
                pairs.append(choices[0] if label == "minimum" else choices[-1])
        masses = [mass(key) for key in pairs] if pairs else [0.]*6
        run = drive.simulate(arm, refs, [0.]*6, plant_acceleration=body_solver(masses))
        if label == "zero" and (run["rows"] != old["rows"] or run["failure"] != old["failure"]):
            raise ValueError("Zero added mass failed to reproduce archived trajectory")
        runs[label] = dict(pairs=pairs, masses_kg=masses, total_mass_kg=sum(masses),
                           trajectory_sha256=drive._digest(run["rows"]), **run)
    return {**{k: case[k] for k in ("wall_mm", "design_sha256", "reference_sha256", "source_run_sha256")},
            "joint_to_carrier":[[j.name, j.parent] for j in arm.actuated_joints()], "runs": runs}


def study():
    load = drive.baseline.prior.prior.geom.task.postures.prior.load
    source = load(*drive.fixed.SOURCE)
    feedback = load(*screen.geometry.SOURCE)
    ref_source = drive.baseline.prior.payload.basis.SOURCE
    refs = {c["design_sha256"]: c["rollout"] for c in load(*ref_source)["cases"]}
    controls = {c["design_sha256"]: next(r for r in c["runs"] if r["plant_hz"] == 400) for c in feedback["cases"]}
    cases = source["cases"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(evaluate, cases, [refs[c["design_sha256"]] for c in cases],
                                [controls[c["design_sha256"]] for c in cases], [source["catalog"]]*len(cases)))
    return dict(schema="daedalus.inspection_drive_body.v1", screen_sha256=drive.fixed.SOURCE[1],
                catalog_sha256=source["catalog_sha256"], feedback_sha256=screen.geometry.SOURCE[1],
                motion_sha256=ref_source[1], policy_sha256=feedback["policy_sha256"], demo_sha256=feedback["demo_sha256"],
                payload_kg=.25, plant_hz=400, control_hz=20, torque_limit_nm=10., task_limit_m=.005, cases=results,
                scope="Point masses on parent links at joint origins; first mass is ground-fixed. Minimum and maximum "
                      "total motor plus gearbox mass per joint among previously passing generic pairs. Rotating shaft "
                      "inertia held at zero throughout to isolate body mass. Controller omits added masses. "
                      "Actual mounts, CoM offsets, body tensors, envelopes, thermal duty and hardware remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
