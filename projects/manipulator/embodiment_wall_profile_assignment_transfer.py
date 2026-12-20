"""Transfer matched and torque-only geometry to the second development panel row."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_factorial as factorial
from .embodiment_wall_profile_matrix import STATION_SHA, station
from .embodiment_fixture_ik import digest, load_spec, MANIFEST_SHA256

FACTORIAL_SHA = "1d03374b3da103c868ae8d540c2fbeca0456cd7128afa5c5772bcb361a91faa3"
bias = factorial.pair.bias


def verify_task(task):
    if (task["task_id"],task["split"],task["lineage"],task["task_sha256"]) != (
        station.TASK,"development","panel_rows-v1",station.TASK_SHA
    ) or digest({k:v for k,v in task.items() if k!="task_sha256"}) != station.TASK_SHA:
        raise ValueError("Unexpected target task, split, lineage or digest")


def replay(fractions):
    return bias.prior.pilot.simulate(len(fractions),wall_mm=5.94,indicated_mm=5.92,torque_matches_physical=True,
                                     task_id=station.TASK,task_sha256=station.TASK_SHA,adoption_fractions=fractions)


def study():
    ref=bias.prior.ref
    spec=load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task=next(t for t in spec["tasks"] if t["task_id"]==station.TASK)
    verify_task(task)
    source=ref.frozen("embodiment-wall-profile-factorial-v1.json",FACTORIAL_SHA)
    matched=ref.frozen("embodiment-wall-profile-station-v1.json",STATION_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",bias.prior.CONTROL_SHA)
    design=source["model_walls_mm"]
    vectors=[c["fractions"] for c in source["cases"]]
    if (matched["task_sha256"]!=task["task_sha256"] or source["task_sha256"]!=bias.prior.pilot.TASK_SHA or
        source["split"]!=matched["split"] or matched["split"]!="development" or
        source["velocity_phase"]!=0. or matched["velocity_phase"]!=0. or source["actual_wall_mm"]!=matched["actual_wall_mm"] or
        vectors!=[c["fractions"] for c in matched["cases"]] or
        any(source[k]!=matched[k] for k in ("nominal_nm_rad","required_margin_nm_rad","tracking_cap_m","displacement_limit_m"))):
        raise ValueError("Incompatible frozen transfer controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(replay,vectors))
    a,b=trials
    shared=a["prefix_count"]==b["prefix_count"]==98
    if shared and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Different pre-adoption histories or fits for the torque-only profile pair")
    cases=[]
    for i,trial in enumerate(trials):
        base=matched["cases"][i]["trial"]
        if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"]!=base["forearm_mass_kg"]:
            raise ValueError("Different physical mass")
        panel2={}
        for name,run in (("matched",base),("torque_only",trial)):
            cell=factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,run,control)
            cell.pop("reading_error_um")
            cell.pop("indicated_mm")
            cell["fit_mass_kg"]=run["run"]["fit"]["mass_kg"] if run["run"]["fit"] else None
            panel2[name]=cell
        panel1={n:source["cases"][i]["comparison"][n] for n in panel2}
        cases.append(dict(fractions=vectors[i],new_torque_trial=trial,station01=panel1,station02=panel2,
                          both_stations_pass={n:panel1[n]["passed"] and panel2[n]["passed"] for n in panel2},
                          torque_vs_matched_prefix_equal=trial["prefix_sha256"]==base["prefix_sha256"]
                          if trial["prefix_count"]==base["prefix_count"]==98 else None))
    return dict(schema="daedalus.wall_profile_assignment_transfer.v1",split=task["split"],lineage=task["lineage"],
                task_id=station.TASK,task_sha256=station.TASK_SHA,station01_task_sha256=source["task_sha256"],
                source_sha256=dict(manifest=MANIFEST_SHA256,factorial=FACTORIAL_SHA,station02_matched=STATION_SHA,limits=bias.prior.CONTROL_SHA),
                physical_wall_mm=5.94,velocity_phase=0.,model_walls_mm={n:design[n] for n in ("matched","torque_only")},
                nominal_nm_rad=matched["nominal_nm_rad"],loss_fraction=matched["loss_fraction"],
                required_margin_nm_rad=matched["required_margin_nm_rad"],tracking_cap_m=matched["tracking_cap_m"],
                displacement_limit_m=matched["displacement_limit_m"],mass_cap_kg=matched["mass_cap_kg"],cases=cases,
                common_torque_only_prefix_and_fit_verified=shared,
                scope="Two development tasks on the same panel-row lineage, two discrete geometry assignments. "
                      "Station 02 matched outcomes reused by digest. Zero encoder phase, sampled one-way structure.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
