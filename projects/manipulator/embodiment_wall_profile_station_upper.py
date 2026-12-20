"""Replay station 02 at its 5.98 mm upper manufacturing endpoint in two specified cells."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_evidence as v1
from . import embodiment_wall_profile_assignment_transfer as transfer

PARENT_FILE = "embodiment-wall-profile-evidence-v1.json"
PARENT_SHA = "6109bb47678c5bf0b98e9ffb6933b40dc7a7a435095074347dac16fca68108f8"
CELLS = (("matched", 0.), ("torque_only", .5))


def replay(cell, *, fractions, wall_mm=5.98, task_id=transfer.station.TASK, task_sha=transfer.station.TASK_SHA, cells=CELLS):
    if wall_mm not in (5.96,5.98) or cell not in cells:
        raise ValueError("Unexpected station 02 upper-endpoint condition")
    assignment, origin = cell
    geometry = dict(indicated_mm=round(wall_mm-.02,2), torque_matches_physical=True) if assignment=="torque_only" else {}
    return transfer.bias.prior.pilot.simulate(len(fractions), wall_mm=wall_mm, adoption_fractions=fractions,
            velocity_phase=origin,task_id=task_id,task_sha256=task_sha,**geometry)


def study(*,wall_mm=5.98,parent_file=PARENT_FILE,parent_sha=PARENT_SHA,schema="daedalus.wall_profile_station_upper.v1",
          task_id=transfer.station.TASK,task_sha=transfer.station.TASK_SHA,cells=CELLS):
    parent = v1.ref.frozen(parent_file,parent_sha)
    spec = transfer.load_spec((v1.ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task = next(t for t in spec["tasks"] if t["task_id"]==task_id)
    if (task["split"]!="development" or task["lineage"]!="panel_rows-v1" or task["task_sha256"]!=task_sha or
        transfer.digest({k:v for k,v in task.items() if k!="task_sha256"})!=task_sha):
        raise ValueError("Unexpected development task identity")
    for assignment,origin in cells:
        if v1.query(parent,task["task_id"],wall_mm,assignment,origin)["status"]!="unknown":
            raise ValueError("Upper endpoint already has a primary source")
    limits_file = "embodiment-wall-lower-endpoint-v1.json"
    control = v1.ref.frozen(limits_file,parent["sources"][limits_file])
    reference_mass = v1.query(parent,"panel_rows-01",wall_mm,"matched",0.)["metrics"]["forearm_mass_kg"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(partial(replay,fractions=parent["fractions"],wall_mm=wall_mm,task_id=task_id,task_sha=task_sha,cells=cells),cells))
    cases=[]
    for (name,origin),trial in zip(cells,trials,strict=True):
        if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"]!=reference_mass:
            raise ValueError("Upper endpoint geometry differs from mass screen")
        cases.append(dict(assignment=name,velocity_phase=origin,trial=trial,
                          predictor_and_estimator_wall_mm=round(wall_mm-.02,2) if name=="torque_only" else wall_mm,torque_wall_mm=wall_mm,
                          verdict=transfer.bias.prior.verdict(trial,control)))
    return dict(schema=schema,split=task["split"],task_id=task["task_id"],task_sha256=task["task_sha256"],
                source_sha256={parent_file:parent_sha,limits_file:parent["sources"][limits_file],
                               "embodiment-task-family-v1.json":transfer.MANIFEST_SHA256},
                physical_wall_mm=wall_mm,fractions=parent["fractions"],limits=parent["limits"],cases=cases,
                scope="Two previously unsampled development cells. Original frozen schedule, rigid simulation and sampled one-way structural estimate.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
