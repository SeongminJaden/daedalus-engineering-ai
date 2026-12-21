"""Cross the physical forearm wall and assumed tare at fixed calibration holds."""
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_entry_load as beam
from . import embodiment_behavior_clone_payload_bounds as calibration
from . import embodiment_behavior_clone_calibrated_access as access

fb = calibration.fb
TASK = "embodiment-behavior-clone-calibrated-task-v1.json"
TASK_SHA = "4d752ad302de6c1b57fd4ead09548cb06ac1578c84ced25ab40164e3ba669e6c"


def compare(tare, measured, sensitivity, error):
    y = measured-tare
    fit = calibration.identify(sensitivity,y,error)
    ds = sensitivity[1]-sensitivity[0]
    estimates = (y[1]-y[0])/ds
    half = 2*error/abs(ds)
    separation = abs(estimates[0]-estimates[1])
    return dict(fit=fit,channel_estimates_kg=estimates.tolist(),channel_half_widths_kg=half.tolist(),
                interval_gap_kg=float(separation-sum(half)),
                minimum_interval_gap_under_sensor_errors_kg=float(separation-2*sum(half)),
                tare_nm=tare.tolist(),sensor_nm=measured.tolist())


def study():
    c = fb.dynamics.load(access.SOURCE,access.SOURCE_SHA)
    task = fb.dynamics.load(TASK,TASK_SHA)
    sensor = fb.dynamics.load(*calibration.SOURCES["sensors"])
    arm = calibration.loaded.model.source.matched.inputs()[-2]
    arms = {w:beam.section_arm(arm,(50,70,w)) for w in (2,3)}
    if fb.bc._digest(arms[3].model_dump(mode="json")) != c["plant_sha256"] or c["source_sha256"]["sensors"] != calibration.SOURCES["sensors"][1]:
        raise ValueError("Changed calibration arm or sensors")
    mass = task["plant_payload_kg"]
    if mass != c["synthetic_payload_kg"]:
        raise ValueError("Changed payload")
    axes = [sensor["joint_names"].index(name) for name in c["channels"]]
    offsets = np.array([sensor["synthetic_offsets_nm"][name] for name in c["channels"]])
    poses = [r["q_rad"] for r in c["holds"]]
    s = np.array([-(position_jacobian(arm,q).T @ gravity_vector())[axes] for q in poses])
    tares = {w:np.array([joint_torques(a,q,beam.RHO)[axes] for q in poses]) for w,a in arms.items()}
    rows = []
    sections = {}
    for wall,a in arms.items():
        measured = np.array([joint_torques(a,q,beam.RHO,tip_force_n=mass*gravity_vector())[axes]+offsets for q in poses])
        for assumed,tare in tares.items():
            rows.append(dict(physical_wall_mm=wall,tare_wall_mm=assumed,
                             **compare(tare,measured,s,c["independent_per_reading_error_nm"])))
        extrema = {}
        for label,trial in task["cases"].items():
            qs = trial["task"]["control_tick_q_rad"]
            if trial["status"] != "complete" or len(qs)!=73:
                raise ValueError("Missing tracked task poses")
            for tick in (0,24,48,72):
                q = qs[tick]
                load = beam.evaluate(a,q,mass)
                for metric in ("peak_root_normal_stress_pa","tcp_displacement_norm_m","joint_headroom_nm"):
                    value = load[metric]
                    if metric not in extrema or (value<extrema[metric]["value"] if metric=="joint_headroom_nm" else value>extrema[metric]["value"]):
                        extrema[metric] = dict(value=value,controller_case=label,tick=tick,q_rad=q)
        sections[str(wall)] = dict(forearm_mass_kg=a.link("forearm").mass_kg(beam.RHO),static_extrema=extrema)
    return fb.bc.seal(dict(schema="daedalus.bc_wall_tare.v1",calibration_sha256=access.SOURCE_SHA,
        task_sha256=TASK_SHA,channels=c["channels"],plant_payload_kg=mass,per_reading_error_nm=c["independent_per_reading_error_nm"],
        calibration_cases=rows,sections=sections,static_samples_per_wall=8,
        scope="Two fixed mirrored holds. Independent bounded readings and constant offsets per channel. "
              "Positive interval gap detects inconsistency. Minimum gap accounts for adverse sensor errors in "
              "the readings and the admissible error in the fit. At the four waypoint ticks each wall is evaluated statically "
              "at the same two tracked 3 mm trajectories with 250 g at the TCP. Beam displacement is one-way. "
              "No 2 mm closed-loop replay, material acceptance limit, contact or hardware measurement."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
