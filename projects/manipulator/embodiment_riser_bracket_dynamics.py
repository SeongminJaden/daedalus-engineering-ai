"""Nominal bracket incremental inverse dynamics on the frozen 2 s riser command."""
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_riser_bracket_gravity as gravity
from . import embodiment_riser_branch_load as command
from .drive_mount_gravity import _payload_point_acceleration
from .embodiment_fixture_slope_load import DENSITY, point_terms


def increment(arm, q, v, a, bracket):
    fk = forward_kinematics(arm, q)
    rotation = fk.tool[:3, :3]
    center = fk.tool[:3, 3] + rotation @ bracket["center_tool_m"]
    jac = geometric_jacobian(arm, q, center)
    names = [j.name for j in arm.actuated_joints()]
    accel = _payload_point_acceleration(fk, names, center, v, a)
    omega, alpha = np.zeros(3), np.zeros(3)
    for axis, speed, acceleration in zip(jac[3:].T, v, a, strict=True):
        alpha += axis*acceleration + np.cross(omega, axis)*speed
        omega += axis*speed
    inertia = rotation @ bracket["inertia_at_center_tool_axes_kg_m2"] @ rotation.T
    linear = jac[:3].T * bracket["mass_kg"]
    return np.array([linear @ -gravity_vector(), linear @ accel,
                     jac[3:].T @ (inertia @ alpha + np.cross(omega, inertia @ omega))])


def study():
    fb = gravity.attachment.sampled.feedback
    load = fb.runner.fixture.load
    prop = load(gravity.PARENT, gravity.PARENT_SHA)
    source = load(fb.PARENT, fb.PARENT_SHA)
    spline = load(command.PARENT, source["parent_sha256"])
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    arm = fb.loads.prior.ep.peak.beam.section_arm(base, source["section_mm"])
    bracket = prop["cases"]["nominal"]
    poly = CubicHermiteSpline(spline["times_s"], spline["q_rad"], spline["rates_rad_s"])
    sites = command.states(poly, command.prior.SUBDIVISIONS)
    if len(sites) != source["torque"]["sites"]:
        raise ValueError("Command sample roster changed")
    parts, baseline, errors = [], [], []
    zero = np.zeros(arm.dof)
    for site in sites:
        q, v, a = (np.asarray(site[k]) for k in ("q_rad", "velocity_rad_s", "acceleration_rad_s2"))
        terms = increment(arm, q, v, a, bracket)
        rest = increment(arm, q, zero, zero, bracket)
        _, grad = gravity.torques(arm, q, bracket["center_tool_m"], bracket["mass_kg"])
        errors.append(np.max(np.abs(rest.sum(axis=0)-grad)))
        parts.append(terms)
        M, G, bias = point_terms(arm, q, v, source["physical_payload_kg"], source["payload_com_tool_m"])
        baseline.append(inverse_dynamics(arm, q, v, a, DENSITY) + M @ a + G + bias)
    static_error = float(max(errors))
    if not np.isfinite(static_error) or static_error > 1e-10:
        raise ValueError("Stationary bracket torque differs from potential-energy gradient")
    parts, baseline = np.array(parts), np.array(baseline)
    added = parts.sum(axis=1)
    augmented = baseline + added
    joints = {}
    for i, old in enumerate(source["torque"]["joint_peaks"]):
        def witness(column):
            t = int(np.argmax(np.abs(column)))
            return dict(**{k:sites[t][k] for k in ("segment", "subdivision", "time_s")},
                        gravity_nm=parts[t,0,i], translation_nm=parts[t,1,i], rotation_nm=parts[t,2,i],
                        bracket_nm=added[t,i], baseline_nm=baseline[t,i], augmented_nm=augmented[t,i])
        b = witness(baseline[:, i])
        if (abs(b["baseline_nm"]-old["signed_peak_nm"]) > 1e-11 or
            (b["segment"],b["subdivision"]) != (old["segment"],old["subdivision"])):
            raise ValueError("Original prescribed torque peak differs")
        w = witness(augmented[:,i])
        joints[old["joint"]] = dict(limit_nm=old["limit_nm"], baseline_margin_nm=old["margin_nm"],
                                    augmented_margin_nm=old["limit_nm"]-abs(w["augmented_nm"]),
                                    augmented_peak=w, bracket_peak=witness(added[:,i]),
                                    motion_only_peak=witness(parts[:,1:,i].sum(axis=1)))
    return dict(schema="daedalus.riser_bracket_dynamics.v1", command_load_sha256=fb.PARENT_SHA,
                command_spline_sha256=source["parent_sha256"], bracket_inertia_sha256=gravity.PARENT_SHA,
                bracket_kg=bracket["mass_kg"], payload_kg=source["physical_payload_kg"], gravity_world_m_s2=gravity_vector().tolist(),
                duration_s=source["duration_s"], sample_count=len(sites), max_rest_gradient_error_nm=static_error,
                by_joint=joints, all_sampled_augmented_margins_nonnegative=all(r["augmented_margin_nm"]>=0 for r in joints.values()),
                scope="Frozen prescribed joint spline; both acceleration sides sampled at each internal knot. "
                      "Nominal solid bracket rotates rigidly with tool. No bracket-augmented feedback, flexible response, "
                      "intersample torque guarantee or physical drive validation.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
