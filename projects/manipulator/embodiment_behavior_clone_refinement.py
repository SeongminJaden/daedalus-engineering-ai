"""Compare endpoint-error convergence under fixed 48 Hz sampled feedback."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import embodiment_behavior_clone_feedback as fb

SOURCE = "embodiment-behavior-clone-feedback-v1.json"
SOURCE_SHA = "7206c174a6c0c906b992c9d8b925afe68518554415842174d9d3034f74ebac3c"
TOL_UM = 2.


def additional_runs(name, integrator="semi_implicit_euler"):
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    if (parent["control_hz"],parent["kp_s2"],parent["kd_s"],parent["limit_nm"]) != (
            fb.HZ,fb.KP,fb.KD,fb.dynamics.LIMIT_NM):
        raise ValueError("Controller changed")
    source=fb.dynamics.load(fb.dynamics.SOURCE,parent["knots_file_sha256"])
    pair=next(p for p in source["pairs"] if p["pair_id"]==parent["pair_id"])
    arm=fb.bc._changed_forearm_length(fb.bc.build_arm(),pair["forearm_change_m"])
    knots=pair["policies"][name]["knots"]
    if (fb.bc._digest(arm.model_dump(mode="json"))!=parent["design_sha256"] or
            fb.bc._digest([pair["design_sha256"],pair["task_id"],name,knots])!=parent["results"][name]["trajectory_sha256"]):
        raise ValueError("Arm or trajectory changed")
    q=np.asarray([k["q_rad"] for k in knots])
    return [fb.simulate(arm,q,parent["goal_base_m"],n,integrator=integrator) for n in (4,8)]


def compare(errors):
    changes=[]
    previous=None
    for hz, pair in errors:
        values={k:v for k,v in pair.items()}
        a,b=pair["teacher"],pair["learned"]
        values["learned_minus_teacher"]=b-a if a is not None and b is not None else None
        if previous is not None:
            old_hz,old=previous
            delta={k:v-old[k] if v is not None and old[k] is not None else None for k,v in values.items()}
            checks={k:abs(d)<=TOL_UM if d is not None else None for k,d in delta.items()}
            status="unassessed" if None in checks.values() else "within_tolerance" if all(checks.values()) else "inconclusive"
            changes.append(dict(from_hz=old_hz,to_hz=hz,endpoint_errors_um=values,signed_change_um=delta,
                                within_tolerance=checks,status=status))
        previous=hz,values
    return changes


def study():
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        new=dict(zip(names,pool.map(additional_runs,names),strict=True))
    errors=[]
    for i,hz in enumerate((48,96,192,384)):
        values={}
        for name in names:
            run=parent["results"][name][("coarse","fine")[i]] if i<2 else new[name][i-2]
            value=run["endpoint_goal_error_m"]
            values[name]=value*1e6 if value is not None else None
        errors.append((hz,values))
    changes=compare(errors)
    return fb.bc.seal(dict(schema="daedalus.bc_feedback_refinement.v1",parent_file_sha256=SOURCE_SHA,
                           checkpoint_sha256=parent["checkpoint_sha256"],pair_id=parent["pair_id"],
                           design_sha256=parent["design_sha256"],task_id=parent["task_id"],
                           trajectory_sha256={k:parent["results"][k]["trajectory_sha256"] for k in names},
                           split="development",control_hz=fb.HZ,tolerance_um=TOL_UM,
                           new_runs=new, successive_refinements=changes,finest_comparison=changes[-1]["status"],
                           scope="Identical matched references, ideal plant and 48 Hz controller. "
                           "Endpoint values are Euclidean distances to the task goal at 1.5 s. "
                           "The paired difference is learned minus teacher. Each check compares successive "
                           "estimates at the inclusive 2 µm tolerance. A check is not a bound on the exact solution."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
