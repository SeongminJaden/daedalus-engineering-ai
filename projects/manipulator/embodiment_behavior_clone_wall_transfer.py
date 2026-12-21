"""Apply the 4 mm controller to the 3 mm plant and compare against matched inertia."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_wall_feedback as matched

SOURCE="embodiment-behavior-clone-wall-feedback-v1.json"
SOURCE_SHA="249fb6d19e4b8d6d96d8eb157dd3e93ae533e5a860717ced51e2767b0cae63ff"


def study():
    fb=matched.fb
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    _,_,pair,goal,controller,plant,key=matched.inputs()
    if (parent["variant_sha256"]!=key or parent["original_design_sha256"]!=fb.bc._digest(controller.model_dump(mode="json"))
            or key!=fb.bc._digest(plant.model_dump(mode="json")) or parent["source_pair_id"]!=pair["pair_id"]
            or goal!=parent["goal_base_m"] or parent["control_hz"]!=fb.HZ):
        raise ValueError("Changed controller, physical plant, task or goal")
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(names,pool.map(matched.run,names,(True,True)),strict=True))
    rows=[]
    for i,hz in enumerate((192,384)):
        endpoints={}
        metrics={}
        for n in names:
            old=parent["cases"][n]["runs"]
            new=cases[n]["runs"]
            a,b=(old[i],new[i]) if old and new else ({},{})
            metric={}
            for k in ("endpoint_goal_error_m","tracking_rms_m","requested_margin_nm","clipped_updates"):
                metric[k]=None if a.get(k) is None or b.get(k) is None else b[k]-a[k]
            endpoints[n]=None if b.get("endpoint_goal_error_m") is None else b["endpoint_goal_error_m"]*1e6
            metrics[n]=metric
        rows.append(dict(plant_hz=hz,transfer_endpoints_um=endpoints,transfer_minus_matched=metrics))
    def differences(row):
        return {n:None if (v:=row["transfer_minus_matched"][n]["endpoint_goal_error_m"]) is None else 1e6*v for n in names}
    return fb.bc.seal(dict(schema="daedalus.bc_wall_transfer.v1",matched_file_sha256=SOURCE_SHA,
        split="development",task_id=pair["task_id"],source_pair_id=pair["pair_id"],goal_base_m=goal,
        plant_design_sha256=key,controller_design_sha256=parent["original_design_sha256"],
        checkpoint_sha256=parent["checkpoint_sha256"],trajectory_sha256=parent["source_trajectory_sha256"],
        control_hz=fb.HZ,cases=cases,comparisons=rows,tolerance_um=matched.short.ref.TOL_UM,
        endpoint_refinement=matched.short.ref.compare([(r["plant_hz"],r["transfer_endpoints_um"]) for r in rows])[0],
        contrast_refinement=matched.short.ref.compare([(r["plant_hz"],differences(r)) for r in rows])[0],
        scope="Same rigid 3 mm short arm, original task, references and feedback gains. Controller inverse "
              "dynamics alone uses 4 mm mass and inertia, including gravity. Requested torque is clipped before "
              "the common midpoint plant update. Beam gravity is postprocessed on the new final pose."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
