"""Fixed-controller lateral replay with one output-referred shoulder inertia in the plant."""
import json
import math

import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_lateral_shoulder_sizing as sizing

source = sizing.prior.source
loaded = sizing.physics.loaded
point = loaded.payload.point


def plant(joint, inertia):
    if not math.isfinite(inertia) or inertia < 0:
        raise ValueError("Invalid reflected inertia")

    def solve(arm, q, v, torque, density):
        payload_matrix, gravity, velocity = point.terms(arm, q, v, loaded.MASS)
        matrix = point.mass_matrix(arm, q, density) + payload_matrix
        matrix[joint, joint] += inertia
        bias = point.coriolis_matrix(arm, q, v, density) @ v + point.gravity_torques(arm, q, density) + gravity + velocity
        return np.linalg.solve(matrix, torque - bias)

    return solve


def replay(arm, measure, state, knots, goal, inertia, limits):
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = plant(shoulder, inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    q, v = map(np.array, (state["q_rad"], state["qd_rad_s"]))
    trace, stocks, demands = [], [], []
    previous = stop = None
    for tick in range(17):
        ref, speed, acc = loaded.reference(knots, [16], tick)
        error = math.dist(forward_kinematics(arm, q).tool_position(), goal)
        row = dict(tick=tick, time_s=tick/32, q_rad=q.tolist(), qd_rad_s=v.tolist(),
                   reference_q_rad=ref.tolist(), task_error_m=error, command=None)
        trace.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < 16:
            request = loaded.payload.torque(arm, q, v, acc + 36*(ref-q) + 12*(speed-v), loaded.MASS)
            applied = np.clip(request, -4., 4.)
            row["command"] = dict(requested_nm=request.tolist(), applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(applied != request).tolist())
        for side, torque in (("incoming", previous), ("outgoing", applied)):
            if torque is not None:
                acceleration = solve(arm, q, v, torque, 2700.)
                b = beam.response(arm, section, (q,v,acceleration), loaded.MASS, torque, elbow)
                demands.append(dict(tick=tick, side=side, stress_pa=b["peak_stress_pa"],
                                    displacement_m=b["tip_displacement_m"], projection_error_nm=b["elbow_projection_error_nm"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick, substep=sub+1, reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = applied
    complete = stop is None and trace[-1]["tick"] == 16
    commands = [r["command"] for r in trace if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    stress = max(r["stress_pa"] for r in demands)
    displacement = max(r["displacement_m"] for r in demands)
    checks = dict(completed=complete, unclipped=clips == 0, tracking=error <= limits["goal_limit_m"] if complete else None,
                  stress_pa=stress <= limits["stress_limit_pa"], displacement_m=displacement <= limits["displacement_limit_m"],
                  stock=all(len(s["pairs"]) == 10 and all(p["status"] == "positive_gap" for p in s["pairs"]) for s in stocks))
    return dict(inertia_kg_m2=inertia, checks=checks, passed=all(x is True for x in checks.values()), stop=stop,
                terminal_error_m=error if complete else None, clipped_commands=clips, stress_pa=stress,
                displacement_m=displacement, peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                shoulder_peak_applied_nm=max(abs(c["applied_nm"][shoulder]) for c in commands),
                min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),
                trace_sha256=source.digest(trace), stock_sha256=source.digest(stocks), trace=trace, beam=demands)


def audit():
    pin = source.radial.previous.pinned
    name = "embodiment-radial-lateral-adaptation-v1.json"
    sha = sizing.prior.choice.PINS["radial-lateral-adaptation"]
    parent = pin(source.ARCHIVE.with_name(name), sha)
    tolerance = pin(sizing.TOL, sizing.TOL_SHA)
    group = parent["evaluation"]["3.5"]
    state = tolerance["cases"]["3.5"]["start"]
    site = group["sites"][0]["adapted"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    knots = [state["reference_q_rad"], site["ik"]["retarget_q_rad"]]
    refs = [dict(time_s=i/32, reference_q_rad=loaded.reference(knots,[16],i)[0].tolist()) for i in range(17)]
    if (source.digest(state) != group["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"] != group["design_sha256"]
            or source.digest(refs) != site["run"]["references_sha256"] or parent["adapted_model_sha256"] != tolerance["model_sha256"]
            or (parent["control_hz"],parent["plant_hz"],parent["kp"],parent["kd"],parent["payload_kg"]) != (32,256,36,12,.125)):
        raise ValueError("Geometry, model, clock or reference mismatch")
    parts = sizing.references()
    measure = sizing.physics.schedule.stock_evaluator(arm)
    runs = {}
    for part, inertia in [("zero",0.)] + [(k,v["ideal_output_rotor_inertia_kg_m2"]) for k,v in parts.items()]:
        result = replay(arm,measure,state,knots,site["goal_m"],inertia,parent["limits"])
        if part == "zero" and any(result[k] != site["run"][k] for k in ("trace_sha256","stock_sha256","checks")):
            raise ValueError("Zero-inertia replay differs from archived baseline")
        runs[part] = result
    return dict(schema="daedalus.lateral_rotor_replay.v1", sources={name:sha,sizing.TOL.name:sizing.TOL_SHA,
                "drivetrain/sourced.py":sizing.drive.CATALOG_SHA}, task=parent["heldout_task"], goal_m=site["goal_m"],
                start_sha256=group["start_sha256"], design_sha256=group["design_sha256"], policy_sha256=parent["adapted_model_sha256"],
                command=site["decision"],references_sha256=source.digest(refs),limits=parent["limits"],runs=runs,
                installed_drive_qualification=None, scope="Conditional plant-only rotor inertia from common achieved donor start")


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
