"""Test the frozen retimed schedule at the upper wall on the two critical station 01 cells."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_schedule_stations as previous
from .embodiment_wall_lower_endpoint import MASS_SHA
from .embodiment_wall_profile_station import UPPER_SHA

STATIONS_SHA="6de9028cf1a6e67cc7b31fd9541df1ef8eda4ef07b10bc2fcd8fdf3e50d76b15"
matrix=previous.prior.matrix
bias=matrix.phase.bias
CELLS=(("matched",0.),("torque_only",.5))


def replay(cell,*,fractions):
    if cell not in CELLS:
        raise ValueError("Unexpected upper-endpoint condition")
    name,origin=cell
    geometry=dict(indicated_mm=5.96,torque_matches_physical=True) if name=="torque_only" else {}
    return bias.prior.pilot.simulate(len(fractions),wall_mm=5.98,velocity_phase=origin,adoption_fractions=fractions,**geometry)


def study():
    ref=bias.prior.ref
    full=ref.frozen("embodiment-wall-profile-schedule-stations-v1.json",STATIONS_SHA)
    src=full["source_sha256"]
    first=ref.frozen("embodiment-wall-profile-schedule-matrix-v1.json",src["station01"])
    upper=ref.frozen("embodiment-wall-profile-upper-v1.json",UPPER_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",src["limits"])
    mass=ref.frozen("embodiment-wall-mass-v1.json",MASS_SHA)["toleranced_grid"]["selected"]
    fractions=full["fractions"]["retimed"]
    if (fractions!=first["fractions"] or first["task_sha256"]!=upper["task_sha256"] or
        mass["actual_upper_mm"]!=5.98 or mass["maximum_mass_kg"]!=control["worst_manufactured_mass_kg"]):
        raise ValueError("Changed station, frozen fractions or upper mass")
    archived_b,=(r["trial"] for r in upper["cases"] if r["fractions"]==full["fractions"]["profile_B"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(replay,fractions=fractions),CELLS))
    cases=[]
    for (name,origin),trial in zip(CELLS,trials,strict=True):
        if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"]!=mass["maximum_mass_kg"]:
            raise ValueError("Trial forearm mass differs from frozen manufacturing geometry")
        lower,=(r["retimed"] for r in first["cases"] if (r["assignment"],r["velocity_phase"])==(name,origin))
        row=matrix.phase.prior.factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,trial,control)
        row.pop("indicated_mm")
        row.pop("reading_error_um")
        paired=matrix.compare(name,origin,archived_b,trial,control) if name=="matched" else None
        if paired is not None:
            paired["source"]="new_replay"
        cases.append(dict(assignment=name,velocity_phase=origin,predictor_and_estimator_wall_mm=5.98 if name=="matched" else 5.96,
                          torque_wall_mm=5.98,trial=trial,retimed_lower=lower,retimed_upper=row,
                          upper_B_comparison=paired))
    return dict(schema="daedalus.wall_profile_schedule_upper.v1",split=first["split"],task_id=first["task_id"],
                task_sha256=first["task_sha256"],physical_wall_mm=5.98,fractions=fractions,
                source_sha256=dict(stations=STATIONS_SHA,station01=src["station01"],upper_B=UPPER_SHA,
                                   mass=MASS_SHA,limits=src["limits"]),
                nominal_nm_rad=first["nominal_nm_rad"],loss_fraction=first["loss_fraction"],
                required_margin_nm_rad=first["required_margin_nm_rad"],tracking_cap_m=first["tracking_cap_m"],
                mass_cap_kg=first["mass_cap_kg"],manufactured_mass_kg=mass["maximum_mass_kg"],
                mass_headroom_kg=first["mass_cap_kg"]-mass["maximum_mass_kg"],displacement_limit_m=first["displacement_limit_m"],
                both_pass=all(r["retimed_upper"]["passed"] for r in cases),cases=cases,
                scope="Exact frozen schedule and original support. Two station 01 cells on the upper endpoint. "
                      "Archived upper profile B exists for matched zero only. One-way structural estimates on sampled rigid states.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
