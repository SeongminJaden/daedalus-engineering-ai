"""Sample Cartesian interpolation errors and loaded output torque on the frozen 2 s transfer."""
import hashlib
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from .embodiment_forward import frozen_arms, point_terms
from .embodiment_path import COM, TARGETS, waypoints
from .embodiment_tasks import ROOT

PATH_SHA256 = "9fda116658a6f9e5672ddcf78a93d35c54c49393899069f409a51554492ed50b"
SUBDIVISIONS = 8


def segment_samples(q, times, subdivisions):
    slopes = np.gradient(q, times, axis=0)
    slopes[[0, -1]] = 0.
    coefficients = CubicHermiteSpline(times, q, slopes).c
    for i, h in enumerate(np.diff(times)):
        a, b, c, d = coefficients[:, i]
        for j in range(subdivisions + 1):
            x = h * j / subdivisions
            yield (i, j, ((a*x + b)*x + c)*x + d, (3*a*x + 2*b)*x + c, 6*a*x + 2*b)


def analyze(arm, design, reference):
    q = np.array([r["q_rad"] for r in design["waypoints"]])
    times = np.linspace(0., 2., len(q))
    rows = []
    for i, j, position, speed, accel in segment_samples(q, times, SUBDIVISIONS):
        index = i * SUBDIVISIONS + j
        target = reference[index]
        p, r = np.array(target["position_base_m"]), np.array(target["rotation_base"])
        t = forward_kinematics(arm, position).tool
        mass, gravity, velocity = point_terms(arm, position, speed, .5, COM)
        torque = inverse_dynamics(arm, position, speed, accel, 2700.) + mass @ accel + gravity + velocity
        side = "right" if j == 0 else "left" if j == SUBDIVISIONS else "interior"
        rows.append(dict(segment=i, time_s=2*target["time_fraction"], side=side,
            qdd_rad_s2=accel.tolist(), requested_output_nm=torque.tolist(),
            position_error_m=float(np.linalg.norm(t[:3,3]-p)),
            angle_error_rad=Rotation.from_matrix(r @ t[:3,:3].T).magnitude(),
            center_error_m=float(np.linalg.norm(t[:3,3]+t[:3,:3]@COM-(p+r@COM)))))
    peaks = np.max(np.abs([row["requested_output_nm"] for row in rows]),axis=0)
    errors = {}
    for field in ("position_error_m", "angle_error_rad", "center_error_m"):
        worst = max(rows, key=lambda row:row[field])
        errors[field] = dict(value=worst[field], segment=worst["segment"], time_s=worst["time_s"])
    screens = []
    for shoulder in (10., 2.):
        limits = np.array([10.,shoulder,10.,10.,10.,10.])
        screens.append(dict(limits_nm=limits.tolist(), passes=bool(np.all(peaks<=limits)),
                            joint_margins_nm=(limits-peaks).tolist()))
    return dict(role=design["role"], design_sha256=design["design_sha256"], sampled_maxima=errors,
                peak_abs_output_nm=peaks.tolist(), sampled_screens=screens, samples=rows)


def study():
    raw = (ROOT/"embodiment-path-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PATH_SHA256:
        raise ValueError("Frozen path archive digest mismatch")
    path = next(p for p in json.loads(raw)["paths"] if p["path_id"] == "forward_to_offset")
    arms = {role:(choice, arm) for role,choice,arm in frozen_arms()}
    reference = waypoints(TARGETS[0],TARGETS[1],(len(path["reference"])-1)*SUBDIVISIONS)
    cases = []
    for design in path["designs"]:
        choice, arm = arms[design["role"]]
        if choice["design_sha256"] != design["design_sha256"] or not any(
                s["duration_s"] == 2. and s["status"] == "pass" for s in design["schedules"]):
            raise ValueError("A matched design with a passing 2 s kinematic path is required")
        cases.append(analyze(arm, design, reference))
    return dict(schema="daedalus.path_load.v1", path_sha256=PATH_SHA256, path_id=path["path_id"], duration_s=2.,
                subdivisions_per_segment=SUBDIVISIONS, joint_names=[j.name for j in arm.actuated_joints()],
                payload_kg=.5, payload_center_tool_m=COM, density_kg_m3=2700., cases=cases,
                scope="Sampled rigid-link inverse dynamics and attached point mass, ideal output torques, no friction or contact. Internal knots include both acceleration limits. No tracking simulation.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
