"""Replay station 02 at its 5.98 mm upper manufacturing endpoint in two specified cells."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_evidence as v1
from . import embodiment_wall_profile_assignment_transfer as transfer

PARENT_FILE = "embodiment-wall-profile-evidence-v1.json"
PARENT_SHA = "6109bb47678c5bf0b98e9ffb6933b40dc7a7a435095074347dac16fca68108f8"
CELLS = (("matched", 0.), ("torque_only", .5))


def replay(cell, *, fractions):
    if cell not in CELLS:
        raise ValueError("Unexpected station 02 upper-endpoint condition")
    assignment, origin = cell
    geometry = dict(indicated_mm=5.96, torque_matches_physical=True) if assignment=="torque_only" else {}
    return transfer.bias.prior.pilot.simulate(len(fractions), wall_mm=5.98, adoption_fractions=fractions,
            velocity_phase=origin,task_id=transfer.station.TASK,task_sha256=transfer.station.TASK_SHA,**geometry)


def study():
    parent = v1.ref.frozen(PARENT_FILE,PARENT_SHA)
    spec = transfer.load_spec((v1.ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task = next(t for t in spec["tasks"] if t["task_id"]==transfer.station.TASK)
    transfer.verify_task(task)
    for assignment,origin in CELLS:
        if v1.query(parent,task["task_id"],5.98,assignment,origin)["status"]!="unknown":
            raise ValueError("Upper endpoint already has a primary source")
    limits_file = "embodiment-wall-lower-endpoint-v1.json"
    control = v1.ref.frozen(limits_file,parent["sources"][limits_file])
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(partial(replay,fractions=parent["fractions"]),CELLS))
    cases=[]
    for (name,origin),trial in zip(CELLS,trials,strict=True):
        if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"]!=control["worst_manufactured_mass_kg"]:
            raise ValueError("Upper endpoint geometry differs from mass screen")
        cases.append(dict(assignment=name,velocity_phase=origin,trial=trial,
                          predictor_and_estimator_wall_mm=5.96 if name=="torque_only" else 5.98,torque_wall_mm=5.98,
                          verdict=transfer.bias.prior.verdict(trial,control)))
    return dict(schema="daedalus.wall_profile_station_upper.v1",split=task["split"],task_id=task["task_id"],task_sha256=task["task_sha256"],
                source_sha256={PARENT_FILE:PARENT_SHA,limits_file:parent["sources"][limits_file],
                               "embodiment-task-family-v1.json":transfer.MANIFEST_SHA256},
                physical_wall_mm=5.98,fractions=parent["fractions"],limits=parent["limits"],cases=cases,
                scope="Two previously unsampled development cells. Original frozen schedule, rigid simulation and sampled one-way structural estimate.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
