"""Two static poses with a common tool-frame mass and first moment per candidate."""
import json

import numpy as np
from scipy.optimize import linprog

from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_load_envelope as envelope


SOURCES = {
    "start_envelope": ("embodiment-behavior-clone-load-envelope-v1.json",
                       "3ddd5a2a68c5eed08dcc99ebfb02be17f50cd852331ba344f5e57a8c635e0fcd"),
    "poses": ("embodiment-behavior-clone-pose-pairs-v1.json",
              "49a4c021dbe8c80320eb63ee1869056d083bba9c4c0b13123db73330cdb8bb4c"),
}


def minimize_gap(tare, coeff, mass_bounds, radius):
    """Minimize max channel difference using masses and tool-local first moments."""
    # For each wall, x = [mass, mass * center_x, mass * center_y, mass * center_z].
    lo, hi = mass_bounds
    design = np.column_stack((coeff, -coeff))
    n = len(tare)
    signed = np.vstack((design, -design))
    rows = list(np.column_stack((signed, -np.ones(2*n))))
    bounds = list(np.r_[-tare, tare])
    for i in (0, 4):
        for j in range(1, 4):
            for sign in (-1, 1):
                row = np.zeros(9)
                row[i], row[i+j] = -radius, sign
                rows.append(row)
                bounds.append(0.)
    block = [(lo, hi)] + [(None, None)]*3
    fit = linprog([0]*8 + [1], A_ub=rows, b_ub=bounds, bounds=block*2 + [(0, None)],
                  options={"primal_feasibility_tolerance": 1e-10})
    if not fit.success:
        raise ValueError(fit.message)
    dual = -fit.ineqlin.marginals
    weights = dual[:n] - dual[n:2*n]
    weights /= max(1., sum(abs(weights)))
    # For any common first moment h, |h_i| <= r*m. Compute a lower bound by
    # taking the minimum weighted channel difference over the two mass boxes.
    projected = weights @ coeff
    lower = weights @ tare
    for sign in (1, -1):
        slope = sign*projected[0] - radius*sum(abs(projected[1:]))
        lower += min(lo*slope, hi*slope)
    params = fit.x[:8].reshape(2, 4)
    upper = max(abs(tare + design @ fit.x[:8]))
    if abs(upper-lower) > 1e-9:
        raise ValueError("Primal and independent projected bounds disagree")
    return params, dict(lower_nm=float(max(0.,lower-1e-12)), upper_nm=float(upper+1e-12),
                        projection_weights=weights.tolist())


def study():
    start, poses = [envelope.fb.dynamics.load(*value) for value in SOURCES.values()]
    q = [poses["poses"][str(tick)]["q_rad"] for tick in (0, 60)]
    if q[0] != start["q_rad"]:
        raise ValueError("Mismatched start")
    arm = envelope.access.loaded.model.source.matched.inputs()[-2]
    arms = [envelope.access.tare.beam.section_arm(arm,(50,70,wall)) for wall in (2,3)]
    channels = start["channels"]
    indices = [next(i for i,j in enumerate(arm.actuated_joints()) if j.name == c) for c in channels]
    def torque(a, pose, mass, center):
        fk = forward_kinematics(a,pose)
        point = fk.tool_position() + fk.tool[:3,:3] @ center
        body = joint_torques(a,pose,envelope.access.loaded.model.source.DENSITY)[indices]
        return body - [fk.joint_axes[c] @ np.cross(point-fk.joint_origins[c], mass*gravity_vector())
                       for c in channels]
    def predict(a, mass, center):
        return np.concatenate([torque(a,pose,mass,center) for pose in q])
    zero = np.zeros(3)
    tares = [predict(a,0,zero) for a in arms]
    unit = predict(arms[0],1,zero)
    coeff = np.column_stack([unit-tares[0]] + [predict(arms[0],1,v)-unit for v in np.eye(3)])
    archived = start["cases"][-1]
    mass_bounds = archived["mass_limits_kg"]
    radius = envelope.MAX_RADIUS_M
    error = start["per_reading_error_nm"]
    def score(params):
        torques = [predict(a,p[0],p[1:]/p[0]) for a,p in zip(arms,params,strict=True)]
        delta = torques[0]-torques[1]
        return dict(ideal_torques_nm=[t.tolist() for t in torques], difference_nm=delta.tolist(),
                    common_reading_possible_by_pose=[bool(max(abs(pair)) <= 2*error+1e-12)
                                                     for pair in delta.reshape(2,2)])
    prior = []
    for wall in ("2mm","3mm"):
        w = archived["witness_by_wall"][wall]
        m = w["mass_kg"]
        prior.append(np.r_[m, m*np.array(w["load_center_tool_m"])])
    params, interval = minimize_gap(tares[0]-tares[1],coeff,mass_bounds,radius)
    replay = score(params)
    if abs(max(abs(np.array(replay["difference_nm"]))) - interval["upper_nm"]) > 1e-9:
        raise ValueError("Direct gravity replay disagrees with optimization")
    return envelope.fb.bc.seal(dict(schema="daedalus.bc_load_pair.v1",
        source_sha256={k:v[1] for k,v in SOURCES.items()}, channels=channels,
        reference_ticks=[0,60], q_rad=q, mass_limits_kg=mass_bounds,center_half_width_m=radius,
        per_reading_error_nm=error, archived_witness=score(prior), minimizing_replay=replay,
        closest_models=[dict(wall_mm=w,mass_kg=p[0],center_tool_m=(p[1:]/p[0]).tolist())
                        for w,p in zip((2,3),params,strict=True)],
        minimax_gap=interval, conservative_separation_margin_nm=interval["lower_nm"]-2*error,
        full_envelope_status=("separated" if interval["lower_nm"]>2*error else
                              "ambiguous" if all(replay["common_reading_possible_by_pose"]) else "unresolved"),
        scope="Synthetic static torque at nominal tick 0 and tick 60 poses. Calibrated channel offsets cancel. "
              "Mass and tool-frame center remain constant across channels and poses within each hypothesis. "
              "The second pose uses the selected commanded calibration stop. Acquisition, actual settling, "
              "sensor validation and uncalibrated offsets are outside this comparison."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
