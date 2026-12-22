"""Closed-loop sensitivity to ideal, joint-local, output-referred drive inertia."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_development_drive_inertia as fixed
from . import embodiment_development_pareto_feedback as baseline
from .embodiment_pilot import _digest

SOURCE = ("embodiment-development-drive-inertia-v1.json",
          "44fddfb309081422055c44e921682336126d23b23b50291891e1679ecf44bf7c")
plant = baseline.fb.plant


def plant_solver(inertia):
    diagonal = np.asarray(inertia, dtype=float)
    if diagonal.shape != (6,) or not np.isfinite(diagonal).all() or np.any(diagonal < 0):
        raise ValueError("Expected six finite nonnegative output inertias")
    addition = np.diag(diagonal)

    def acceleration(arm, q, v, tau, density):
        pm, pg, pv = plant.terms(arm, q, v, .25)
        mass = plant.mass_matrix(arm, q, density) + pm + addition
        bias = plant.coriolis_matrix(arm, q, v, density) @ v + plant.gravity_torques(arm, q, density) + pg + pv
        return np.linalg.solve(mass, tau - bias)
    return acceleration


def simulate(arm, refs, inertia, *, plant_acceleration=None):
    solve = plant_solver(inertia) if plant_acceleration is None else plant_acceleration
    q, v = np.array(refs[0]["q_rad"]), np.array(refs[0]["qd_rad_s"])
    rows = []
    failure = None
    for i, ref in enumerate(refs):
        xyz = forward_kinematics(arm, q).tool_position()
        row = dict(step=i, q_rad=q.tolist(), v_rad_s=v.tolist(), command=None,
                   target_error_m=float(np.linalg.norm(xyz - ref["target_m"])),
                   reference_error_m=float(np.linalg.norm(xyz - ref["tool_after_m"])))
        rows.append(row)
        if i == len(refs) - 1:
            break
        a = (np.asarray(refs[i+1]["interval_qdd_rad_s2"]) + plant.fb.KP * (ref["q_rad"] - q)
             + plant.fb.KD * (ref["qd_rad_s"] - v))
        tau = plant.torque(arm, q, v, a, None, delta=0., payload_kg=.25)
        applied = np.clip(tau, -10., 10.)
        row["command"] = dict(requested_nm=tau.tolist(), applied_nm=applied.tolist(), clipped=bool(np.any(applied != tau)))
        for j in range(20):
            q, v = plant.fb.midpoint_step(arm, q, v, applied, .05/20, plant_acceleration=solve)
            if not np.isfinite([q, v]).all() or not arm.within_limits(q, tol=0.):
                failure = dict(step=i, substep=j+1, q_rad=q.tolist() if np.isfinite(q).all() else None)
                break
        if failure:
            break
    errors = [r["target_error_m"] for r in rows]
    commands = [r["command"] for r in rows if r["command"]]
    return dict(rows=rows, failure=failure, completed=failure is None, pass_ticks=sum(e <= .005 for e in errors),
                peak_error_m=max(errors), terminal_error_m=None if failure else errors[-1],
                peak_requested_nm=max(abs(x) for c in commands for x in c["requested_nm"]),
                clipped_commands=sum(c["clipped"] for c in commands))


def evaluate(case, refs, old):
    model = baseline.prior.prior.model
    arm = baseline.prior.replay.screen.section_arm(model._changed_forearm_length(model.build_arm(), -.02),
                                                     (50, 70, case["wall_mm"]))
    if (_digest(arm.model_dump(mode="json")) != case["design_sha256"] or _digest(refs) != case["reference_sha256"]
            or _digest(old) != case["source_run_sha256"]):
        raise ValueError("Changed plant, reference or control")
    runs = {}
    for label in ("zero", "minimum", "maximum"):
        vector = [0.] * 6 if label == "zero" else [j[label]["output_referred_inertia_kg_m2"] for j in case["joints"]]
        run = simulate(arm, refs, vector)
        if label == "zero" and (run["rows"] != old["rows"] or run["failure"] != old["failure"]):
            raise ValueError("Zero inertia failed to reproduce archived control")
        runs[label] = dict(added_joint_inertia_kg_m2=vector, trajectory_sha256=_digest(run["rows"]), **run)
    return {**{k: case[k] for k in ("wall_mm", "design_sha256", "reference_sha256", "source_run_sha256")}, "runs": runs}


def study():
    load = baseline.prior.prior.geom.task.postures.prior.load
    frozen = load(*SOURCE)
    controls = load(*fixed.screen.geometry.SOURCE)
    source = baseline.prior.payload.basis.SOURCE
    refs = {c["design_sha256"]: c["rollout"] for c in load(*source)["cases"]}
    runs = {c["design_sha256"]: next(r for r in c["runs"] if r["plant_hz"] == 400) for c in controls["cases"]}
    cases = frozen["cases"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(evaluate, cases, [refs[c["design_sha256"]] for c in cases],
                                [runs[c["design_sha256"]] for c in cases]))
    return dict(schema="daedalus.inspection_drive_feedback.v1", inertia_source_sha256=SOURCE[1],
                feedback_source_sha256=fixed.screen.geometry.SOURCE[1], motion_source_sha256=source[1],
                policy_sha256=controls["policy_sha256"], demo_sha256=controls["demo_sha256"],
                payload_kg=.25, plant_hz=400, control_hz=20, torque_limit_nm=10., task_limit_m=.005,
                kp=plant.fb.KP, kd=plant.fb.KD, cases=results,
                scope="Plant-only constant diagonal shaft inertia; unchanged controller and zero-order-held torque. "
                      "Illustrative archetypes from fixed-motion screen. No motor body mass, carrier coupling, "
                      "transmission losses, torque-speed curve, thermal duty or physical drive validation.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
