"""Static holding torque against a specified external tool-local force and free couple."""
import argparse
import json

import numpy as np
from core.assembly import forward_kinematics, geometric_jacobian
from physics.dynamics.equations import gravity_torques
from . import embodiment_arch_wrench_stress as archive


def external_torque(arm, q, force_n, couple_nm, offset_m, *, frame="tool"):
    vectors = np.asarray([force_n, couple_nm, offset_m], dtype=float)
    if frame != "tool" or vectors.shape != (3, 3) or not np.isfinite(vectors).all():
        raise ValueError("Expected finite tool-local force, free couple and offset")
    rotation = forward_kinematics(arm, q).tool[:3, :3]
    force, couple, offset = vectors
    wrench = np.concatenate((rotation @ force, rotation @ (couple + np.cross(offset, force))))
    return geometric_jacobian(arm, q).T @ wrench


def study(ratings_nm, force_n=(0., -1., 0.), couple_nm=(.05, 0., 0.), offset_m=(0., 0., .02)):
    limits = np.asarray(ratings_nm, dtype=float)
    if limits.shape != (6,) or not np.isfinite(limits).all() or np.any(limits <= 0):
        raise ValueError("Supply six finite positive joint output torque limits in N m")
    report = archive.study(force_n, couple_nm, offset_m)
    reference, thin = archive.origin.prior.arms()
    arms = {2: thin, 3: archive.origin.prior.dyn.arch.wall.section_arm(reference, (50, 70, 3))}
    for case in report["cases"]:
        arm = arms[case["wall_mm"]]
        archive.verify_design(arm, case["design_sha256"])
        for row in case["samples"]:
            accepted = row.pop("response") is not None
            row.pop("zero_control")
            row["torques"] = None
            if accepted:
                q = row["q_rad"]
                gravity = gravity_torques(arm, q, 2700.)
                external = external_torque(arm, q, force_n, couple_nm, offset_m)
                control = gravity - external_torque(arm, q, np.zeros(3), np.zeros(3), offset_m)
                required = gravity - external
                margin = limits - abs(required)
                row["torques"] = dict(external_nm=external.tolist(), zero_wrench_hold_nm=control.tolist(),
                                      required_hold_nm=required.tolist(), margin_nm=margin.tolist(),
                                      within_limits=bool(np.all(margin >= 0)))
    report.update(schema="daedalus.arch_wrench_torque.v1", hypothetical_limits_nm=limits.tolist(),
                  joint_names=[joint.name for joint in thin.actuated_joints()], density_kg_m3=2700.,
                  scope="Static rigid equilibrium. Load acts on the arm. Holding torque equals modeled "
                        "self-weight compensation minus external generalized torque. Zero payload. "
                        "Limits are caller-supplied symmetric joint output limits. No motor or thermal validation.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True)
    parser.add_argument("--force-n", type=float, nargs=3, default=(0., -1., 0.))
    parser.add_argument("--couple-nm", type=float, nargs=3, default=(.05, 0., 0.))
    parser.add_argument("--offset-m", type=float, nargs=3, default=(0., 0., .02))
    args = parser.parse_args()
    print(json.dumps(study(args.limits_nm, args.force_n, args.couple_nm, args.offset_m), indent=2, allow_nan=False))
