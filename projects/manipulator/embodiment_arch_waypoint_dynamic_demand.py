"""Paired prescribed rest-to-rest motion through a straight or elbow-offset midpoint.

Both routes stop at the midpoint and have identical total time. Each leg uses
the slowest leg's duration under the archived illustrative speed/acceleration
caps. Gravity and rigid-body inertial loads drive an equivalent-static forearm
beam. Sample peaks omit vibration, elastic feedback, payload, tool forces,
friction and tracking. The straight path retains its CAD intersections.
"""
import argparse
import json
import math

import numpy as np

from . import embodiment_arch_waypoint_gravity_work as work
from . import embodiment_demo_pose_beam as beam
from .embodiment_arch_abstention_timing import required_duration

SOURCE = ("embodiment-arch-waypoint-gravity-work-v1.json",
          "62aeb05dc3639feb983d52cc8cb554bf686b002eec935fb7b9a6c092c4bd0626")
METRICS = ("max_abs_torque_nm", "peak_stress_pa", "tip_displacement_m")


def screen(peaks, limits):
    if set(limits) - set(METRICS):
        raise ValueError("Unknown limit")
    results = {}
    for key in METRICS:
        cap = limits.get(key)
        if cap is not None and (not math.isfinite(cap) or cap < 0):
            raise ValueError("Limits must be finite and nonnegative")
        value = peaks[key]["value"]
        results[key] = dict(limit=cap, status="unassessed" if cap is None else
                            ("within" if value <= cap else "exceeds"))
    return results


def study(limits=None):
    grid = work.clearance.local.grid
    fixed = grid.fixed
    parent = fixed.load(*SOURCE)
    path = fixed.load(*work.SOURCE)
    if any(parent[k] != path[k] for k in ("design_sha256", "via_sha256", "seed_sha256", "gate", "target_sha256")):
        raise ValueError("Different paired route")
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), path["forearm_change_m"])
    arm.tool_offset_m += fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = path["height_mm"]/1000
    if fixed.bc._digest(arm.model_dump(mode="json")) != parent["design_sha256"]:
        raise ValueError("Different rigid-body assembly")
    props = beam.section(arm)
    base = beam.payload.base
    # At zero payload every rigid body gravity/inertia term is linear in the
    # common density, as are fixed-section stress and elastic displacement.
    density = parent["density_kg_m3"]
    ratio = density / base.DENSITY
    props["mass_kg"] = arm.link("forearm").mass_kg(density)
    elbow = next(i for i, j in enumerate(arm.actuated_joints()) if j.child == "forearm")
    start, via, end = np.array(path["q_vertices"])
    routes = {"straight": [start, (start+end)/2, end], "detour": [start, via, end]}
    dt = max(required_duration(float(np.max(abs(b-a)))) for knots in routes.values()
             for a, b in zip(knots, knots[1:]))
    cases = {}
    for name, knots in routes.items():
        rows = []
        for leg, (a, b) in enumerate(zip(knots, knots[1:])):
            for i in range(65):
                u = i/64
                q, v, acc = base.state(a, b, u, dt)
                if not arm.within_limits(q, tol=0.):
                    raise ValueError("Interpolated configuration exceeds travel")
                tau = base.inverse_dynamics(arm, q, v, acc, density)
                reference = beam.response(arm, props, (q,v,acc), 0., tau/ratio, elbow)
                structural = {key: ratio*reference[key] for key in
                              ("peak_stress_pa", "tip_displacement_m", "elbow_projection_error_nm")}
                rows.append(dict(leg=leg, index=i, time_s=(leg+u)*dt, q_rad=q.tolist(),
                                 qd_rad_s=v.tolist(), qdd_rad_s2=acc.tolist(), torque_nm=tau.tolist(),
                                 max_abs_torque_nm=float(np.max(abs(tau))), **structural))
        peaks = {}
        for key in METRICS:
            witness = max(rows, key=lambda r:r[key])
            peaks[key] = dict(value=witness[key], leg=witness["leg"], index=witness["index"])
        cases[name] = dict(samples=rows, peaks=peaks, scenario=screen(peaks, limits or {}))
    return dict(schema="daedalus.arch_waypoint_dynamic_demand.v1", scope=__doc__,
                sources={**parent["sources"], SOURCE[0]:SOURCE[1]}, section=props, leg_duration_s=dt,
                total_duration_s=2*dt, speed_bound_rad_s=1., acceleration_bound_rad_s2=8.,
                payload_kg=0., beam_reference_density_kg_m3=base.DENSITY, beam_load_scale=ratio, stock_controls=parent["stock_controls"], cases=cases,
                **{k:parent[k] for k in ("task", "name", "target_sha256", "design_sha256", "seed_sha256",
                                         "via_sha256", "checkpoint_file_sha256", "gate", "joint_names", "density_kg_m3")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for metric in METRICS:
        parser.add_argument("--"+metric.replace("_","-"), type=float)
    print(json.dumps(study(vars(parser.parse_args())), sort_keys=True, separators=(",", ":"), allow_nan=False))
