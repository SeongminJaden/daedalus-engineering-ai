"""Test the transferred profile B at a half-bin velocity quantizer origin on station 01."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_assignment_transfer as prior

TRANSFER_SHA = "0b9a86688a8b7cdbea65973f5b47551df0eb07739515b1feefb1454f1527c388"
NAMES = ("matched","torque_only")
bias = prior.bias


def replay(name, *, fractions):
    if name not in NAMES:
        raise ValueError("Unknown frozen model assignment")
    geometry = dict(indicated_mm=5.92,torque_matches_physical=True) if name=="torque_only" else {}
    return bias.prior.pilot.simulate(len(fractions),wall_mm=5.94,adoption_fractions=fractions,velocity_phase=.5,**geometry)


def compare(name,trial,old,old_cell,control):
    full = trial["prefix_count"]==old["prefix_count"]==98
    if full and trial["prefix_sha256"]!=old["prefix_sha256"]:
        raise ValueError("Changed pre-fit history across encoder phases")
    if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"]!=old["forearm_mass_kg"]:
        raise ValueError("Changed physical mass")
    row = prior.factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,trial,control)
    row.pop("reading_error_um")
    row.pop("indicated_mm")
    row["fit_mass_kg"]=trial["run"]["fit"]["mass_kg"] if trial["run"]["fit"] else None
    effects=prior.factorial.pair.difference(trial,row,old,old_cell)
    return dict(assignment=name,half_trial=trial,zero=old_cell,half=row,half_minus_zero=effects)


def study():
    ref=bias.prior.ref
    transfer=ref.frozen("embodiment-wall-profile-assignment-transfer-v1.json",TRANSFER_SHA)
    source=ref.frozen("embodiment-wall-profile-factorial-v1.json",prior.FACTORIAL_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",source["source_sha256"]["limits"])
    b,=(c for c in transfer["cases"] if c["both_stations_pass"]["torque_only"])
    vector=b["fractions"]
    matched=ref.frozen("embodiment-wall-profile-screen-v1.json",source["source_sha256"]["matched"])
    torque=ref.frozen("embodiment-wall-profile-torque-v1.json",source["source_sha256"]["torque_only"])
    old={"matched":next(c["trial"] for c in matched["cases"] if c["profile"]["fractions"]==vector),
         "torque_only":next(c["trial"] for c in torque["cases"] if c["fractions"]==vector)}
    if (source["task_sha256"]!=bias.prior.pilot.TASK_SHA or source["split"]!="development" or
        source["velocity_phase"]!=0. or transfer["source_sha256"]["factorial"]!=prior.FACTORIAL_SHA):
        raise ValueError("Unexpected frozen development controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(replay,fractions=vector),NAMES))
    return dict(schema="daedalus.wall_profile_assignment_phase.v1",split=source["split"],
                task_id=source["task_id"],task_sha256=source["task_sha256"],actual_wall_mm=source["actual_wall_mm"],
                profile="B",fractions=vector,velocity_phase=.5,control_velocity_phase=0.,
                source_sha256=dict(transfer=TRANSFER_SHA,factorial=prior.FACTORIAL_SHA,**{k:source["source_sha256"][k] for k in ("matched","torque_only","limits")}),
                model_walls_mm=transfer["model_walls_mm"],nominal_nm_rad=transfer["nominal_nm_rad"],
                loss_fraction=transfer["loss_fraction"],required_margin_nm_rad=transfer["required_margin_nm_rad"],
                tracking_cap_m=transfer["tracking_cap_m"],displacement_limit_m=transfer["displacement_limit_m"],
                mass_cap_kg=transfer["mass_cap_kg"],
                cases=[compare(n,r,old[n],b["station01"][n],control) for n,r in zip(NAMES,trials,strict=True)],
                scope="One half-bin shift of the estimator velocity quantizer, one development task and stock endpoint. "
                      "Rigid tracking and sampled one-way deflection. No change to controller timing.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
