"""Finish the two-station frozen schedule comparison at station 02, half-bin origin."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_schedule_transfer as prior

ZERO_SHA="dd7c00de437db5764b1cc5deadfc9acfc0e276448c124147437e7aaf239f361a"
NAMES=("matched","torque_only")
LABELS=("profile_B","retimed")


def replay(args):
    name,fractions=args
    if name not in NAMES:
        raise ValueError("Unknown model assignment")
    geometry=dict(indicated_mm=5.92,torque_matches_physical=True) if name=="torque_only" else {}
    return prior.transfer.bias.prior.pilot.simulate(len(fractions),wall_mm=5.94,adoption_fractions=fractions,
                    velocity_phase=.5,task_id=prior.transfer.station.TASK,task_sha256=prior.transfer.station.TASK_SHA,**geometry)


def study():
    ref=prior.transfer.bias.prior.ref
    zero=ref.frozen("embodiment-wall-profile-schedule-transfer-v1.json",ZERO_SHA)
    station1=ref.frozen("embodiment-wall-profile-schedule-matrix-v1.json",zero["source_sha256"]["station01"])
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",zero["source_sha256"]["limits"])
    spec=prior.transfer.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task=next(t for t in spec["tasks"] if t["task_id"]==prior.transfer.station.TASK)
    prior.transfer.verify_task(task)
    if (zero["task_sha256"]!=task["task_sha256"] or zero["velocity_phase"]!=0. or
        any(zero[k]!=station1[k] for k in ("fractions","profile_B_fractions","model_walls_mm","required_margin_nm_rad",
                                             "tracking_cap_m","nominal_nm_rad","loss_fraction","mass_cap_kg","displacement_limit_m"))):
        raise ValueError("Changed frozen study inputs")
    fractions={"profile_B":zero["profile_B_fractions"],"retimed":zero["fractions"]}
    keys=[(n,k) for n in NAMES for k in LABELS]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=dict(zip(keys,pool.map(replay,[(n,fractions[k]) for n,k in keys]),strict=True))
    cases=[]
    for n in NAMES:
        old,new=(trials[n,k] for k in LABELS)
        row=prior.matrix.compare(n,.5,old,new,control)
        row["source"]="new_replay"
        zero_case,=(c for c in zero["cases"] if c["assignment"]==n)
        if zero_case["trial"]["prefix_count"]==new["prefix_count"]==98 and zero_case["trial"]["prefix_sha256"]!=new["prefix_sha256"]:
            raise ValueError("Changed physical prefix between estimator phases")
        cases.append(dict(**row,trials={k:trials[n,k] for k in LABELS}))
    def counts(rows):
        return {k:sum(r[k]["passed"] for r in rows) for k in LABELS}
    combined=[*station1["cases"],*zero["cases"],*cases]
    return dict(schema="daedalus.wall_profile_schedule_stations.v1",source_sha256={"station02_zero":ZERO_SHA,**zero["source_sha256"]},
                task_sha256=task["task_sha256"],task_id=task["task_id"],split=task["split"],velocity_phase=.5,
                physical_wall_mm=zero["physical_wall_mm"],fractions=fractions,model_walls_mm=zero["model_walls_mm"],
                nominal_nm_rad=zero["nominal_nm_rad"],loss_fraction=zero["loss_fraction"],required_margin_nm_rad=zero["required_margin_nm_rad"],
                tracking_cap_m=zero["tracking_cap_m"],displacement_limit_m=zero["displacement_limit_m"],mass_cap_kg=zero["mass_cap_kg"],
                cases=cases,station02_counts=counts([*zero["cases"],*cases]),all_eight_counts=counts(combined),
                scope="Both development stations, two discrete velocity quantizer origins and two geometry assignments. "
                      "Four new half-bin simulations. Earlier controls joined by digest. One physical wall and sampled one-way structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
