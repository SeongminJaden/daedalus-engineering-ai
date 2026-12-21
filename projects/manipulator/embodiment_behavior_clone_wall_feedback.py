"""Matched rigid 3 mm short-arm replay using the original 4 mm joint references."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from core.assembly import forward_kinematics
from physics.dynamics.inertia import link_inertia
from . import embodiment_behavior_clone_wall as wall
from . import embodiment_behavior_clone_short as short

fb = short.fb
BASE = "embodiment-behavior-clone-short-v1.json"
BASE_SHA = "c68b9adf825289b9e9b2667208d514e733be36e9c597d20e56fe493d34d843b4"
SCREEN = "embodiment-behavior-clone-wall-v1.json"
SCREEN_SHA = "b3f2c022260c65df4fc40949d28fc0ff99cb491d26beeb8baa432fb1d353982a"


def inputs():
    baseline=fb.dynamics.load(BASE,BASE_SHA)
    screen=fb.dynamics.load(SCREEN,SCREEN_SHA)
    _,pair,goal=short.matched_pair()
    arm=fb.bc._changed_forearm_length(fb.bc.build_arm(),-.02)
    variant=wall.section_arm(arm,(50,70,3))
    key=fb.bc._digest(variant.model_dump(mode="json"))
    if (baseline["short_pair_id"]!=pair["pair_id"] or baseline["task_id"]!=pair["task_id"]
            or screen["checkpoint_sha256"]!=baseline["checkpoint_sha256"] or
            screen["sections"][key]["source_design_sha256"]!=pair["design_sha256"] or
            pair["design_sha256"]!=fb.bc._digest(arm.model_dump(mode="json"))):
        raise ValueError("Frozen comparison inputs differ")
    return baseline,screen,pair,goal,arm,variant,key


def run(name, retain_original_controller=False, use_plant_gravity=False, *, use_original_gravity=False):
    if use_plant_gravity and use_original_gravity:
        raise ValueError("Specify only one gravity model")
    base,screen,pair,goal,arm,variant,key=inputs()
    policy=pair["policies"][name]
    knots=policy["knots"]
    if fb.bc._digest([pair["design_sha256"],pair["task_id"],name,knots])!=base["short_trajectory_sha256"][name]:
        raise ValueError("Changed reference")
    if not policy["passes"]:
        return dict(status="upstream_failure",runs=[])
    q=np.array([k["q_rad"] for k in knots])
    gap=max(float(abs(forward_kinematics(arm,x).tool-forward_kinematics(variant,x).tool).max()) for x in q)
    if gap!=0:
        raise ValueError("Changed knot kinematics")
    runs=[fb.simulate(variant,q,goal,n,integrator="explicit_midpoint",
                      controller_arm=arm if retain_original_controller else variant,
                      gravity_model=arm if use_original_gravity else variant if use_plant_gravity else None) for n in (4,8)]
    old,=[r for r in screen["rows"] if r["variant_sha256"]==key and r["task_id"]==pair["task_id"] and r["policy"]==name]
    gravity=wall.prior.endpoint(variant,runs[-1],goal)
    return dict(status="replayed",max_knot_tool_transform_difference=gap,runs=runs,
                fixed_4mm_pose_3mm_corrected_error_m=old.get("corrected_error_m"),
                new_pose_gravity=gravity)


def study():
    base,_,pair,goal,arm,variant,key=inputs()
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(names,pool.map(run,names),strict=True))
    rows=[]
    for i,hz in enumerate((192,384)):
        vals={}
        diff={}
        for n in names:
            r=cases[n]["runs"][i] if cases[n]["runs"] else {}
            v=r.get("endpoint_goal_error_m")
            vals[n]=None if v is None else 1e6*v
            b=base["short_runs"][n][i]["endpoint_goal_error_m"]
            diff[n]=None if v is None or b is None else 1e6*(v-b)
        rows.append(dict(plant_hz=hz,new_endpoints_um=vals,three_minus_four_um=diff))
    props={}
    for label,model in (("baseline",arm),("variant",variant)):
        link=model.link("forearm")
        props[label]=dict(mass_kg=link.mass_kg(2700.),com_inertia_kg_m2=link_inertia(link,2700.).tolist())
    return fb.bc.seal(dict(schema="daedalus.bc_wall_feedback.v1",baseline_file_sha256=BASE_SHA,screen_file_sha256=SCREEN_SHA,
        split="development",task_id=pair["task_id"],goal_base_m=goal,source_pair_id=pair["pair_id"],
        original_design_sha256=pair["design_sha256"],variant_sha256=key,checkpoint_sha256=base["checkpoint_sha256"],
        source_trajectory_sha256=base["short_trajectory_sha256"],control_hz=fb.HZ,properties=props,cases=cases,
        comparisons=rows,endpoint_refinement=short.ref.compare([(r["plant_hz"],r["new_endpoints_um"]) for r in rows])[0],
        contrast_refinement=short.ref.compare([(r["plant_hz"],r["three_minus_four_um"]) for r in rows])[0],
        scope="Short 50 × 70 mm forearm, 3 mm wall, same bounded 48 Hz feedback, original 4 mm joint knots, "
        "recomputed rigid inertia and gravity in controller and plant. Final beam gravity applied one-way. "
        "No flexible feedback, contact, payload or hardware validation."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
