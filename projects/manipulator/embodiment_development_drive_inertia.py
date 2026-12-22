"""Output-shaft inertia sensitivity on a fixed, previously simulated motion."""
import json

import numpy as np

from drivetrain.gearboxes.catalog import gearboxes
from drivetrain.motors.catalog import motors
from drivetrain.selection.select import Candidate, Requirement
from . import embodiment_development_drive_screen as screen
from .embodiment_pilot import _digest

SOURCE = ("embodiment-development-drive-screen-v1.json",
          "b88d0ba838bb991798b08b2e9c012c54bad1f230a29ff2cb30cb8de432fd59d5")


def fixed_motion(torque, velocity, inertia):
    """Add ideal output-referred acceleration torque, paired in time and sign."""
    velocity = np.asarray(velocity)
    torque = np.asarray(torque)
    if (torque.ndim != 1 or velocity.shape != (torque.size + 1,) or not torque.size
            or not np.isfinite(inertia) or inertia < 0
            or not np.isfinite(velocity).all() or not np.isfinite(torque).all()):
        raise ValueError("Expected finite paired 400 Hz samples and nonnegative inertia")
    added = inertia * np.diff(velocity) * 400
    total = torque + added
    worst = int(np.argmax(np.abs(total)))
    return dict(peak_nm=float(abs(total[worst])), rms_nm=float(np.sqrt(np.mean(total**2))),
                peak_increment_nm=float(np.max(abs(added))), peak_tick=worst,
                signed_base_nm=float(torque[worst]), signed_increment_nm=float(added[worst]),
                intervals_above_10nm=int(np.sum(abs(total) > 10)))


def study():
    load = screen.geometry.paired.prior.prior.geom.task.postures.prior.load
    source = load(*SOURCE)
    trace = load(*screen.TRACE)
    feedback = load(*screen.geometry.SOURCE)
    catalog = [m.model_dump(mode="json") for m in motors()] + [g.model_dump(mode="json") for g in gearboxes()]
    if _digest(catalog) != source["catalog_sha256"]:
        raise ValueError("Changed archetypes")
    choices = {}
    for m in motors():
        for g in gearboxes():
            candidate = Candidate(m, g, Requirement("isolated shaft", 0., 0., 0.))
            choices[m.id + "/" + g.id] = candidate.output_inertia_kg_m2
    cases = []
    for archived, dense, original in zip(source["cases"], trace["cases"], feedback["cases"], strict=True):
        run, = [r for r in original["runs"] if r["plant_hz"] == 400]
        if (len({c["design_sha256"] for c in (archived, dense, original)}) != 1
                or len({c["reference_sha256"] for c in (archived, dense, original)}) != 1
                or _digest(run) != archived["source_run_sha256"]
                or _digest(dense["states"]) != archived["states_sha256"]):
            raise ValueError("Changed source trajectory")
        held = np.repeat([r["command"]["applied_nm"] for r in run["rows"][:-1]], 20, axis=0)
        velocity = np.asarray([s["v_rad_s"] for s in dense["states"]])
        joints = []
        for j, previous in enumerate(archived["joints"]):
            passing = sorted(previous["scalar_catalog_checks"]["passing"], key=lambda k: (choices[k], k))
            baseline = fixed_motion(held[:, j], velocity[:, j], 0.)
            if not np.allclose([baseline["peak_nm"], baseline["rms_nm"]],
                               [previous["peak_output_torque_nm"], previous["move_rms_output_torque_nm"]],
                               rtol=1e-12, atol=1e-15):
                raise ValueError("Zero inertia does not reproduce frozen demand")
            result = {}
            for label, key in (("minimum", passing[0]), ("maximum", passing[-1])):
                result[label] = dict(pair=key, output_referred_inertia_kg_m2=choices[key],
                                     **fixed_motion(held[:, j], velocity[:, j], choices[key]))
            joints.append(dict(joint=j+1, zero_added_inertia=baseline, **result))
        cases.append({**{k: archived[k] for k in ("wall_mm", "design_sha256", "reference_sha256",
                                                  "states_sha256", "source_run_sha256")}, "joints": joints})
    return dict(schema="daedalus.inspection_drive_inertia.v1", drive_screen_sha256=SOURCE[1],
                trace_sha256=screen.TRACE[1], feedback_sha256=screen.geometry.SOURCE[1],
                catalog_sha256=source["catalog_sha256"], payload_kg=.25, plant_hz=400, cases=cases,
                scope="Fixed-motion inverse demand only. Each joint gets the lowest and highest output-referred "
                      "inertia among its originally passing archetype pairs. Ideal independent shafts, constant "
                      "ratios, no housing mass, carrier coupling, losses or backlash. Added torque is J times "
                      "the signed 2.5 ms interval-mean acceleration. Exceedances compare interval means to the "
                      "simulated 10 Nm cap. The existing loaded feedback model exposes one yaw inertia correction "
                      "only; six installed drives, changed tracking, clipping, vendor fit, and thermal duty are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
