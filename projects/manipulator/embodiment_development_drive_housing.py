"""Four-mm inspection arm sensitivity to hypothetical housing CoM and cube inertia."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector
from . import embodiment_development_drive_body as body

SOURCE = ("embodiment-development-drive-body-v1.json",
          "c366946ea147dcda0db3d79bb8869a066d9e4388ca876757e4aa4154b4e6c5c8")
drive = body.drive


def housing_terms(arm, q, v, masses, offset, edge):
    """Offset is expressed in each parent frame; cube central I = m edge²/6 times identity."""
    joints = arm.actuated_joints()
    names = [j.name for j in joints]
    if any(j.type.value != "revolute" or j.parent != (joints[i-1].child if i else None)
           for i, j in enumerate(joints)):
        raise ValueError("Expected serial revolute plant")
    fk = forward_kinematics(arm, q)
    n = arm.dof
    matrix, gravity, bias = np.zeros((n, n)), np.zeros(n), np.zeros(n)
    for i, joint in enumerate(joints):
        if joint.parent is None or masses[i] == 0:
            continue
        center = fk.joint_origins[joint.name] + fk.link_transforms[joint.parent][:3, :3] @ offset
        jac = geometric_jacobian(arm, q, center, joint.parent)
        linear, angular = jac[:3], jac[3:]
        acc = body._payload_point_acceleration(fk, names[:i], center, v[:i], np.zeros(i))
        matrix += masses[i] * (linear.T @ linear)
        gravity -= linear.T @ (masses[i] * gravity_vector())
        bias += linear.T @ (masses[i] * acc)
        if edge:
            inertia = masses[i] * edge**2 / 6
            omega, alpha = np.zeros(3), np.zeros(3)
            for axis, speed in zip(angular[:, :i].T, v[:i], strict=True):
                alpha += np.cross(omega, axis) * speed
                omega += axis * speed
            matrix += inertia * (angular.T @ angular)
            # Isotropic inertia gives zero gyroscopic moment, omega x I omega.
            bias += inertia * (angular.T @ alpha)
    return matrix, gravity, bias


def simulate(arm, refs, masses, offset, edge):
    masses, offset = np.asarray(masses), np.asarray(offset)
    if (masses.shape != (6,) or not np.isfinite(masses).all() or np.any(masses < 0)
            or offset.shape != (3,) or not np.isfinite(offset).all() or not np.isfinite(edge) or edge < 0):
        raise ValueError("Invalid housing parameters")
    plant = body.plant
    def solve(arm, q, v, tau, density):
        pm, pg, pv = plant.terms(arm, q, v, .25)
        mat, gravity, velocity = housing_terms(arm, q, v, masses, offset, edge)
        mass = plant.mass_matrix(arm, q, density) + pm + mat
        bias = plant.coriolis_matrix(arm, q, v, density) @ v + plant.gravity_torques(arm, q, density) + pg + pv
        return np.linalg.solve(mass, tau - (bias + gravity + velocity))
    return drive.simulate(arm, refs, [0.]*6, plant_acceleration=solve)


def study():
    prior = drive.baseline.prior
    load = prior.prior.geom.task.postures.prior.load
    old = load(*SOURCE)
    case, = [c for c in old["cases"] if c["wall_mm"] == 4]
    reference_source = prior.payload.basis.SOURCE
    ref, = [c["rollout"] for c in load(*reference_source)["cases"] if c["design_sha256"] == case["design_sha256"]]
    model = prior.prior.model
    arm = prior.replay.screen.section_arm(model._changed_forearm_length(model.build_arm(), -.02), (50, 70, 4))
    if drive._digest(arm.model_dump(mode="json")) != case["design_sha256"] or drive._digest(ref) != case["reference_sha256"]:
        raise ValueError("Changed frozen inputs")
    masses = case["runs"]["minimum"]["masses_kg"]
    variants = {"zero_mass": ([0.]*6, [.01,0.,0.], .02), "origin_point": (masses,[0.,0.,0.],0.),
                "offset_point": (masses,[.01,0.,0.],0.), "offset_cube": (masses,[.01,0.,0.],.02)}
    rows = {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = {key:pool.submit(simulate, arm, ref, *params) for key, params in variants.items()}
        for key, job in jobs.items():
            run = job.result()
            original_key = {"zero_mass":"zero", "origin_point":"minimum"}.get(key)
            if original_key is not None:
                control = case["runs"][original_key]
                if run != {k:control[k] for k in run}:
                    raise ValueError("Changed archived feedback control")
            mass, offset, edge = variants[key]
            rows[key] = dict(masses_kg=mass, center_offset_parent_m=offset, cube_edge_m=edge,
                             trajectory_sha256=drive._digest(run["rows"]), **run)
    return dict(schema="daedalus.inspection_drive_housing.v1", parent_sha256=SOURCE[1],
                motion_sha256=reference_source[1], design_sha256=case["design_sha256"], wall_mm=4,
                reference_sha256=case["reference_sha256"], policy_sha256=old["policy_sha256"], demo_sha256=old["demo_sha256"],
                pairs=case["runs"]["minimum"]["pairs"], plant_hz=400, control_hz=20, payload_kg=.25, runs=rows,
                scope="All housing shifts are +10 mm along each parent link's local X. Base-mounted mass is stationary. "
                      "Uniform isotropic cube assumes the catalog mass and illustrative 20 mm edge. Dimensions and offsets "
                      "are independent sensitivity inputs, not vendor geometry. No shaft inertia, packaging, clearance, "
                      "thermal or hardware evaluation. Controller retains original arm and payload dynamics.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
