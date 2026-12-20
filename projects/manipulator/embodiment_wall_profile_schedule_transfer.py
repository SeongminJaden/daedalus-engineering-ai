"""Transfer the frozen retimed schedule to development station 02 at zero quantizer phase."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_schedule_matrix as matrix

MATRIX_SHA="2674a20d744823ca18ad4ddbf736341ae390730082a96acb64803ac6d475a94a"
transfer=matrix.phase.prior


def replay(name,*,fractions):
    if name=="matched":
        return transfer.station.replay(fractions)
    if name=="torque_only":
        return transfer.replay(fractions)
    raise ValueError("Unknown transferred model assignment")


def study():
    ref=transfer.bias.prior.ref
    design=ref.frozen("embodiment-wall-profile-schedule-matrix-v1.json",MATRIX_SHA)
    previous=ref.frozen("embodiment-wall-profile-assignment-transfer-v1.json",matrix.phase.TRANSFER_SHA)
    matched=ref.frozen("embodiment-wall-profile-station-v1.json",transfer.STATION_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",previous["source_sha256"]["limits"])
    spec=transfer.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task=next(r for r in spec["tasks"] if r["task_id"]==transfer.station.TASK)
    transfer.verify_task(task)
    if (previous["task_sha256"]!=task["task_sha256"] or previous["velocity_phase"]!=0. or
        any(design[key]!=previous[key] for key in ("split","model_walls_mm","nominal_nm_rad","loss_fraction",
            "required_margin_nm_rad","tracking_cap_m","mass_cap_kg","displacement_limit_m"))):
        raise ValueError("Changed assignment, development task or limits")
    b=design["profile_B_fractions"]
    old_torque,=(c for c in previous["cases"] if c["fractions"]==b)
    old_matched,=(c["trial"] for c in matched["cases"] if c["fractions"]==b)
    baselines={"matched":old_matched,"torque_only":old_torque["new_torque_trial"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(replay,fractions=design["fractions"]),baselines))
    cases=[]
    for (name,old),trial in zip(baselines.items(),trials,strict=True):
        row=matrix.compare(name,0.,old,trial,control)
        row["source"]="new_replay"
        if row["profile_B"]["passed"]!=old_torque["station02"][name]["passed"]:
            raise ValueError("Profile B control verdict changed")
        cases.append(dict(**row,trial=trial))
    counts={k:sum(r[k]["passed"] for r in cases) for k in ("profile_B","retimed")}
    return dict(schema="daedalus.wall_profile_schedule_transfer.v1",source_sha256=dict(station01=MATRIX_SHA,
                transfer=matrix.phase.TRANSFER_SHA,matched=transfer.STATION_SHA,limits=previous["source_sha256"]["limits"],
                manifest=transfer.MANIFEST_SHA256),split=task["split"],task_id=task["task_id"],task_sha256=task["task_sha256"],
                velocity_phase=0.,physical_wall_mm=design["actual_wall_mm"],fractions=design["fractions"],profile_B_fractions=b,
                model_walls_mm=design["model_walls_mm"],nominal_nm_rad=design["nominal_nm_rad"],loss_fraction=design["loss_fraction"],
                required_margin_nm_rad=design["required_margin_nm_rad"],tracking_cap_m=design["tracking_cap_m"],
                displacement_limit_m=design["displacement_limit_m"],mass_cap_kg=design["mass_cap_kg"],
                cases=cases,station02_pass_counts=counts,all_six_pass_counts={k:counts[k]+design["pass_counts"][k] for k in counts},
                scope="Four frozen station 01 assignment/phase cells and two station 02 zero-phase transfers. "
                      "Station 02 half-bin is unassessed. One physical wall and sampled one-way structural response.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
