"""Single inspection traverse, illustrative joint-output drivetrain demand screen."""
import json

import numpy as np

from drivetrain.gearboxes.catalog import gearboxes
from drivetrain.motors.catalog import motors
from drivetrain.selection.select import Requirement, evaluate_candidate
from . import embodiment_development_feedback_geometry as geometry
from .embodiment_pilot import _digest

TRACE = ("embodiment-development-feedback-geometry-v1.json",
         "b6e1f2b54946eb1c3c73e61b936aacb388a300c2231975b9ca31378c2df42b33")


def demands(states, rows):
    if ([s["index"] for s in states] != list(range(541))
            or [r["step"] for r in rows] != list(range(28))
            or rows[-1]["command"] is not None):
        raise ValueError("Incomplete 400 Hz trajectory or 20 Hz command record")
    for state, row in zip(states[::20], rows, strict=True):
        if any(state[key] != row[key] for key in ("q_rad", "v_rad_s")):
            raise ValueError("Control and integration states differ")
    commands = [r["command"] for r in rows[:-1]]
    if any(c["clipped"] or c["requested_nm"] != c["applied_nm"] for c in commands):
        raise ValueError("Requested output demand differs from applied torque")
    tau = np.array([c["applied_nm"] for c in commands])
    speed = np.array([s["v_rad_s"] for s in states])
    if (tau.shape != (27, 6) or speed.shape != (541, 6)
            or not np.isfinite(tau).all() or not np.isfinite(speed).all()):
        raise ValueError("Invalid joint record")
    accel = np.diff(speed, axis=0) * 400
    result = []
    for j in range(6):
        t, v, a = (int(np.abs(series[:, j]).argmax()) for series in (tau, speed, accel))
        result.append(dict(joint=j + 1, peak_output_torque_nm=abs(tau[t, j]),
                           move_rms_output_torque_nm=np.sqrt(np.mean(tau[:, j] ** 2)),
                           peak_speed_rad_s=abs(speed[v, j]),
                           peak_interval_mean_acceleration_rad_s2=abs(accel[a, j]),
                           torque_control_tick=t, speed_plant_tick=v,
                           acceleration_interval_start_plant_tick=a))
    return result


def archetypes(demand):
    requirement = Requirement(str(demand["joint"]), demand["move_rms_output_torque_nm"],
                              demand["peak_output_torque_nm"], demand["peak_speed_rad_s"])
    passing, rejected = [], {}
    for motor in motors():
        for gear in gearboxes():
            candidate = evaluate_candidate(motor, gear, requirement)
            name = motor.id + "/" + gear.id
            failures = [check.name for check in candidate.checks if not check.passes]
            if failures:
                rejected[name] = failures
            else:
                passing.append(name)
    return dict(passing=passing, rejected=rejected)


def study():
    load = geometry.paired.prior.prior.geom.task.postures.prior.load
    trace, feedback = load(*TRACE), load(*geometry.SOURCE)
    cases = []
    for case in trace["cases"]:
        source, = [c for c in feedback["cases"] if c["design_sha256"] == case["design_sha256"]]
        run, = [r for r in source["runs"] if r["plant_hz"] == 400]
        if (_digest(run) != case["source_run_sha256"] or _digest(case["states"]) != case["states_sha256"]
                or source["reference_sha256"] != case["reference_sha256"]
                or not run["completed"] or (run["controller_payload_kg"], run["plant_payload_kg"]) != (.25, .25)):
            raise ValueError("Unverified trajectory")
        joints = demands(case["states"], run["rows"])
        for joint in joints:
            joint["scalar_catalog_checks"] = archetypes(joint)
        cases.append({**{k: case[k] for k in ("wall_mm", "design_sha256", "reference_sha256",
                                              "states_sha256", "reference_run_id", "source_run_sha256")},
                      "joints": joints})
    catalog = [m.model_dump(mode="json") for m in motors()] + [g.model_dump(mode="json") for g in gearboxes()]
    return dict(schema="daedalus.inspection_drive_screen.v1", trace_archive_sha256=TRACE[1],
                feedback_archive_sha256=geometry.SOURCE[1], catalog_sha256=_digest(catalog), catalog=catalog,
                payload_kg=.25, control_hz=20, plant_hz=400, duration_s=1.35, safety_factor=1.,
                scope="Illustrative generic archetypes. RMS uses 27 equal-duration held torques for one traverse. "
                      "Acceleration is sampled interval-mean. Scalar speed and torque ratings evaluated separately. "
                      "Torque-speed curves, continuous thermal validity, backlash, real actuator ratings, "
                      "mount compatibility and added drive mass/inertia in feedback remain unassessed.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
