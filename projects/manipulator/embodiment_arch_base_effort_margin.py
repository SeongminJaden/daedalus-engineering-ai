"""Scalar output-torque margins for generic archetypes on two archived base-height runs."""
import json
import math

from drivetrain.gearboxes.catalog import gearboxes
from drivetrain.motors.catalog import motors
from drivetrain.selection.select import output_torque_nm
from . import embodiment_arch_base_dynamic as replay
from .embodiment_arch_drive_duty import requirements
from .embodiment_transfer_fixture import load

SOURCE = ("embodiment-arch-base-dynamic-v1.json","0a866eeed57c6578e97663fd551a8b89e5ed9316281fe8825e12e6ea5767e042")
CATALOG = ("embodiment-development-drive-screen-v1.json","b88d0ba838bb991798b08b2e9c012c54bad1f230a29ff2cb30cb8de432fd59d5")


def capacities(motor, gear):
    return dict(peak_nm=min(output_torque_nm(motor.peak_torque_nm,gear),gear.peak_output_torque_nm),
                rms_proxy_nm=min(output_torque_nm(motor.continuous_torque_nm,gear),gear.rated_output_torque_nm))


def margins(available, peak, rms):
    if not all(math.isfinite(v) and v >= 0 for v in (*available.values(),peak,rms)) or rms > peak:
        raise ValueError("Invalid scalar output effort")
    peak_margin, rms_margin = available["peak_nm"]-peak, available["rms_proxy_nm"]-rms
    return dict(peak_headroom_nm=peak_margin,rms_proxy_headroom_nm=rms_margin,
                within_both_torque_bounds=min(peak_margin,rms_margin)>=0)


def study():
    src, registered = load(*SOURCE), load(*CATALOG)
    original = load(*replay.wall.SOURCE)
    source_run = original["variants"][src["variant"]]
    if (src["calls_sha256"] != replay.wall.family.digest(source_run["calls"]) or
            src["runs"][0]["commands"] != source_run["run"]["commands"]):
        raise ValueError("Reference command lineage changed")
    pairs = {}
    catalog = [m.model_dump(mode="json") for m in motors()] + [g.model_dump(mode="json") for g in gearboxes()]
    if registered["catalog_sha256"] != replay.wall.family.digest(catalog) or registered["catalog"] != catalog:
        raise ValueError("Illustrative catalog identity differs")
    for motor in motors():
        for gear in gearboxes():
            pairs[motor.id+"/"+gear.id] = capacities(motor,gear)
    runs = []
    for run in src["runs"]:
        demand = requirements(run,run["sites"][-1]["time_s"],src["joint_names"])
        rows = []
        if demand["status"] == "complete":
            for i, joint in enumerate(demand["joints"]):
                if (joint["peak_abs_nm"] != run["peak_abs_applied_nm"][i] or
                        not math.isclose(joint["rms_nm"],run["time_weighted_rms_applied_nm"][i],rel_tol=1e-12)):
                    raise ValueError("Applied torque reconstruction differs")
                rows.append(dict(**joint, pairs={k:margins(v,joint["peak_abs_nm"],joint["rms_nm"]) for k,v in pairs.items()}))
        runs.append(dict(height_mm=run["height_mm"],design_sha256=run["design_sha256"],status=demand["status"],
                         failure=run["failure"],waypoint_passes=[s["passes"] for s in run["sites"]],
                         clipped_commands=run["clipped_commands"], joints=rows))
    return dict(schema="daedalus.arch_base_effort_margin.v1",sources=dict([SOURCE,CATALOG,replay.wall.SOURCE]),
                calls_sha256=src["calls_sha256"],source_rows_sha256=src["source_rows_sha256"],lineage=src["lineage"],
                catalog_sha256=registered["catalog_sha256"],output_capacities=pairs,applied_safety_factor=1.,
                runs=runs,speed_check=None,continuous_thermal_check=None,overall_drive_feasibility=None,
                scope="Archived applied torque over a single timed synthetic move; illustrative scalar output margins. "
                      "Available torque is limited by the motor through the gearbox and by the gearbox itself. "
                      "RMS is a one-move proxy, with no repeated duty, torque-speed curve, actual joint speed history, "
                      "installed drive mass/inertia, mounting or vendor qualification.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
