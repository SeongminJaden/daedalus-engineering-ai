"""Compare short and reference forearms on one matched development midpoint replay."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from . import embodiment_behavior_clone_midpoint as midpoint

ref = midpoint.ref
fb = ref.fb
SOURCE = "embodiment-behavior-clone-midpoint-v1.json"
SOURCE_SHA = "5d8e2b880c272b155b9b091be9f5283f165fdc90cfcd1e417a6b84b9f79c6b7b"


def matched_pair():
    previous=fb.dynamics.load(SOURCE,SOURCE_SHA)
    source=fb.dynamics.load(fb.dynamics.SOURCE,fb.dynamics.SOURCE_SHA)
    if source["checkpoint_sha256"]!=previous["checkpoint_sha256"] or source["split"]!="development":
        raise ValueError("Frozen checkpoint or split mismatch")
    pair, = [p for p in source["pairs"] if p["task_id"]==previous["task_id"] and p["forearm_change_m"]==-.02]
    goal=next(t["xyz_m"][-1] for t in fb.bc.tasks("development") if t["task_id"]==pair["task_id"])
    return previous,pair,goal


def run_short(name):
    _,pair,goal=matched_pair()
    return run_pair(pair,goal,name)


def run_pair(pair,goal,name):
    arm=fb.bc._changed_forearm_length(fb.bc.build_arm(),pair["forearm_change_m"])
    policy=pair["policies"][name]
    knots=policy["knots"]
    if fb.bc._digest(arm.model_dump(mode="json"))!=pair["design_sha256"] or (
        fb.bc._digest([pair["design_sha256"],pair["task_id"],name,knots])!=policy["trajectory_sha256"]):
        raise ValueError("Changed physical design or reference")
    if not policy["passes"]:
        return [dict(passes=False,termination="upstream_failure",endpoint_goal_error_m=None) for _ in (4,8)]
    q=np.array([k["q_rad"] for k in knots])
    return [fb.simulate(arm,q,goal,n,integrator="explicit_midpoint") for n in (4,8)]


def contrasts(long,short):
    def difference(a,b):
        return None if a is None or b is None else a-b
    design={p:difference(short[p],long[p]) for p in ("learned","teacher")}
    return dict(short_minus_reference_teacher=design["teacher"],short_minus_reference_learned=design["learned"],
                reference_learned_minus_teacher=difference(long["learned"],long["teacher"]),
                short_learned_minus_teacher=difference(short["learned"],short["teacher"]),
                interaction=difference(design["learned"],design["teacher"]))


def study():
    previous,pair,goal=matched_pair()
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=dict(zip(names,pool.map(run_short,names),strict=True))
    rows=[]
    for i,hz in enumerate((192,384)):
        endpoints={}
        for arm,records in (("reference",previous["runs"]),("short",runs)):
            endpoints[arm]={}
            for name in names:
                e=records[name][i]["endpoint_goal_error_m"]
                endpoints[arm][name]=e*1e6 if e is not None else None
        rows.append(dict(plant_hz=hz,endpoints_um=endpoints,
                         contrasts_um=contrasts(endpoints["reference"],endpoints["short"])))
    coarse,fine=rows
    changes={key:None if fine["contrasts_um"][key] is None or val is None else fine["contrasts_um"][key]-val
             for key,val in coarse["contrasts_um"].items()}
    short_check=ref.compare([(r["plant_hz"],r["endpoints_um"]["short"]) for r in rows])[0]
    return fb.bc.seal(dict(schema="daedalus.bc_short_midpoint.v1",reference_file_sha256=SOURCE_SHA,
        knots_file_sha256=fb.dynamics.SOURCE_SHA,task_id=pair["task_id"],goal_base_m=goal,
        checkpoint_sha256=previous["checkpoint_sha256"],short_pair_id=pair["pair_id"],
        reference_pair_id=previous["pair_id"],reference_design_sha256=previous["design_sha256"],
        short_design_sha256=pair["design_sha256"],short_trajectory_sha256={n:pair["policies"][n]["trajectory_sha256"] for n in names},
        split="development",control_hz=fb.HZ,tolerance_um=ref.TOL_UM,short_runs=runs,comparisons=rows,
        short_endpoint_refinement=short_check,contrast_refinement_change_um=changes,
        contrast_within_tolerance={k:None if v is None else abs(v)<=ref.TOL_UM for k,v in changes.items()},
        scope="Explicit midpoint plant, fixed 48 Hz controller and common Cartesian task. Each arm tracks "
              "its own archived joint references. Interaction is the change in learned-minus-teacher endpoint "
              "distance between arms. Two-step numerical agreement on this task does not establish a general ranking."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
