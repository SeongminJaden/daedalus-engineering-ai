"""Evaluate the reference arm at the other frozen diagonal-sweep origin."""
import json
from concurrent.futures import ProcessPoolExecutor

from . import embodiment_behavior_clone_short as prior

fb = prior.fb
ref = prior.ref


def registered():
    previous=fb.dynamics.load(prior.SOURCE,prior.SOURCE_SHA)
    source=fb.dynamics.load(fb.dynamics.SOURCE,fb.dynamics.SOURCE_SHA)
    if source["checkpoint_sha256"]!=previous["checkpoint_sha256"] or source["split"]!="development":
        raise ValueError("Unexpected split or checkpoint")
    tasks=list(fb.bc.tasks("development"))
    old,=[t for t in tasks if t["task_id"]==previous["task_id"]]
    new,=[t for t in tasks if t["task_id"]!=old["task_id"]]
    pair,=[p for p in source["pairs"] if p["task_id"]==new["task_id"] and p["design_sha256"]==previous["design_sha256"]]
    if pair["forearm_change_m"]!=0. or old["family"]!=new["family"]:
        raise ValueError("Expected the reference arm and same development family")
    return previous,old,new,pair


def run(name):
    _,_,task,pair=registered()
    return prior.run_pair(pair,task["xyz_m"][-1],name)


def study():
    previous,old,task,pair=registered()
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=dict(zip(names,pool.map(run,names),strict=True))
    rows=[]
    for i,hz in enumerate((192,384)):
        endpoints={}
        for label,records in (("previous",previous["runs"]),("other",runs)):
            endpoints[label]={}
            for name in names:
                e=records[name][i]["endpoint_goal_error_m"]
                endpoints[label][name]=None if e is None else e*1e6
        diffs=prior.contrasts(endpoints["previous"],endpoints["other"])
        rows.append(dict(plant_hz=hz,endpoints_um=endpoints,
                         other_minus_previous_um={p:diffs["short_minus_reference_"+p] for p in names},
                         policy_difference_um={a:diffs[k] for a,k in (("previous","reference_learned_minus_teacher"),
                                                                     ("other","short_learned_minus_teacher"))},
                         origin_policy_interaction_um=diffs["interaction"]))
    check=ref.compare([(r["plant_hz"],r["endpoints_um"]["other"]) for r in rows])[0]
    origin_check=ref.compare([(r["plant_hz"],r["other_minus_previous_um"]) for r in rows])[0]
    return fb.bc.seal(dict(schema="daedalus.bc_origin_midpoint.v1",prior_midpoint_sha256=prior.SOURCE_SHA,
            knots_file_sha256=fb.dynamics.SOURCE_SHA,task_id=task["task_id"],previous_task_id=old["task_id"],
            origin_base_m=task["xyz_m"][0],previous_origin_base_m=old["xyz_m"][0],goal_base_m=task["xyz_m"][-1],
            design_sha256=pair["design_sha256"],pair_id=pair["pair_id"],previous_pair_id=previous["pair_id"],
            checkpoint_sha256=previous["checkpoint_sha256"],trajectory_sha256={n:pair["policies"][n]["trajectory_sha256"] for n in names},
            split="development",control_hz=fb.HZ,tolerance_um=ref.TOL_UM,runs=runs,comparisons=rows,
            endpoint_refinement=check,origin_contrast_refinement=origin_check,
            scope="One reference arm, two translated development sweeps, their archived joint starts and policies. "
                  "Interaction is the change in learned-minus-teacher endpoint distance at the other origin. "
                  "Sampling refinement addresses numerical sensitivity on these two instances only."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
