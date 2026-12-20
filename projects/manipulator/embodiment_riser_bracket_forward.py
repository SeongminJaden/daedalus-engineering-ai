"""Rigid tool bracket mass and bias terms for the registered serial revolute arm."""
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from core.assembly import forward_kinematics, geometric_jacobian
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from . import embodiment_riser_bracket_dynamics as prior

PARENT = "embodiment-riser-bracket-dynamics-v1.json"
PARENT_SHA = "ae28acd58d817ff94e2fda69257131fc1e142cec6fe112c01b7f0b438998e6e5"


def bracket_terms(arm, q, velocity, bracket):
    """Return additive M(q), b(q,v) for tau = M @ acceleration + b."""
    tool = forward_kinematics(arm, q).tool
    R = tool[:3, :3]
    p = tool[:3, 3] + R @ bracket["center_tool_m"]
    J = geometric_jacobian(arm, q, p)
    inertia = R @ bracket["inertia_at_center_tool_axes_kg_m2"] @ R.T
    matrix = bracket["mass_kg"] * J[:3].T @ J[:3] + J[3:].T @ inertia @ J[3:]
    bias = prior.increment(arm, q, velocity, np.zeros(arm.dof), bracket).sum(axis=0)
    return matrix, bias


def study():
    fb = prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    parent = fixture.load(PARENT, PARENT_SHA)
    source = fixture.load(fb.PARENT, parent["command_load_sha256"])
    spline = fixture.load(prior.command.PARENT, parent["command_spline_sha256"])
    props = fixture.load(prior.gravity.PARENT, parent["bracket_inertia_sha256"])
    bracket = props["cases"]["nominal"]
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    arm = fb.loads.prior.ep.peak.beam.section_arm(base, source["section_mm"])
    path = CubicHermiteSpline(spline["times_s"], spline["q_rad"], spline["rates_rad_s"])
    states = prior.command.states(path, prior.command.prior.SUBDIVISIONS)
    if len(states) != parent["sample_count"]:
        raise ValueError("Frozen sample roster changed")
    zero = np.zeros(arm.dof)
    payload = source["physical_payload_kg"], source["payload_com_tool_m"]
    peaks, minimum, maximum = [], {}, {}
    for state in states:
        q,v,a = (np.array(state[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        M, b = bracket_terms(arm, q, v, bracket)
        point_M, point_G, point_C = prior.point_terms(arm, q, v, *payload)
        total_M = mass_matrix(arm, q, prior.DENSITY) + point_M + M
        total_b = inverse_dynamics(arm, q, v, zero, prior.DENSITY) + point_G + point_C + b
        extra = prior.increment(arm, q, v, a, bracket).sum(axis=0)
        torque = inverse_dynamics(arm, q, v, a, prior.DENSITY) + point_M @ a + point_G + point_C + extra
        recovered = np.linalg.solve(total_M, torque-total_b)
        # Recover b independently at a second acceleration, including stationary command samples.
        alternate = a + np.linspace(-1., 1., arm.dof)
        alt_bias = prior.increment(arm, q, v, alternate, bracket).sum(axis=0) - M @ alternate
        peaks.append(torque)
        site = {k:state[k] for k in ("segment","subdivision","time_s")}
        for collection, metrics, better in (
            (minimum, {"added_eigenvalue_kg_m2":np.linalg.eigvalsh(M)[0],
                       "augmented_eigenvalue_kg_m2":np.linalg.eigvalsh(total_M)[0]}, min),
            (maximum, {"asymmetry_kg_m2":np.max(abs(M-M.T)), "bracket_bias_residual_nm":np.max(abs(extra-M@a-b)),
                       "alternate_acceleration_bias_residual_nm":np.max(abs(alt_bias-b)),
                       "inverse_torque_error_nm":np.max(abs(torque-total_M@a-total_b)),
                       "recovered_acceleration_error_rad_s2":np.max(abs(recovered-a))}, max)):
            for name, value in metrics.items():
                if not np.isfinite(value):
                    raise ValueError("Nonfinite matrix, bias or round trip")
                if name not in collection or better(collection[name]["value"], value) != collection[name]["value"]:
                    collection[name] = dict(value=float(value), **site)
    peaks = np.asarray(peaks)
    for i, joint in enumerate(arm.actuated_joints()):
        idx = int(np.argmax(abs(peaks[:,i])))
        witness = parent["by_joint"][joint.name]["augmented_peak"]
        if (abs(witness["augmented_nm"]-peaks[idx,i])>1e-11 or any(
                states[idx][k] != witness[k] for k in ("segment","subdivision"))):
            raise ValueError("Original augmented peak changed")
    if (minimum["added_eigenvalue_kg_m2"]["value"] < -1e-14 or minimum["augmented_eigenvalue_kg_m2"]["value"] <= 0
        or any(r["value"] > (1e-8 if k=="recovered_acceleration_error_rad_s2" else 1e-11) for k,r in maximum.items())):
        raise ValueError("Forward adapter verification failed")
    return dict(schema="daedalus.riser_bracket_forward.v1", parent_sha256=PARENT_SHA, samples=len(states),
                payload_kg=payload[0], payload_center_tool_m=payload[1], bracket_kg=bracket["mass_kg"],
                gravity_world_m_s2=parent["gravity_world_m_s2"], minimum=minimum, maximum=maximum,
                prescribed_peak_parity=True, scope="Instantaneous forward solves on both acceleration sides of "
                "the registered prescribed trajectory. No time integration, feedback replay or physical validation.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
