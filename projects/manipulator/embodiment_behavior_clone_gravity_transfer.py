"""Isolate gravity compensation on the thin plant with a thick inverse-inertia model."""
from concurrent.futures import ProcessPoolExecutor
import json
from . import embodiment_behavior_clone_wall_transfer as prior

SOURCE="embodiment-behavior-clone-wall-transfer-v1.json"
SOURCE_SHA="d530ca79fad5052f162f6ad48aa32770410eba9e6fad081b1b6aa4c99dd9ca8a"
matched=prior.matched


def study():
    fb=matched.fb
    unchanged=fb.dynamics.load(SOURCE,SOURCE_SHA)
    control=fb.dynamics.load(prior.SOURCE,unchanged["matched_file_sha256"])
    _,_,pair,goal,arm,plant,key=matched.inputs()
    if (key!=unchanged["plant_design_sha256"] or fb.bc._digest(arm.model_dump(mode="json"))!=unchanged["controller_design_sha256"]
            or unchanged["source_pair_id"]!=pair["pair_id"] or unchanged["trajectory_sha256"]!=control["source_trajectory_sha256"]):
        raise ValueError("Different model assignment or references")
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(names,pool.map(matched.run,names,(True,True),(True,True)),strict=True))
    comparisons=[]
    for i,hz in enumerate((192,384)):
        row=dict(plant_hz=hz,endpoints_um={},versus_matched={},versus_unchanged={})
        for n in names:
            new=cases[n]["runs"][i] if cases[n]["runs"] else {}
            endpoint=new.get("endpoint_goal_error_m")
            row["endpoints_um"][n]=None if endpoint is None else 1e6*endpoint
            for label,src in (("versus_matched",control),("versus_unchanged",unchanged)):
                runs=src["cases"][n]["runs"]
                old=runs[i] if runs else {}
                row[label][n]={k:new[k]-old[k] if new.get(k) is not None and old.get(k) is not None else None
                               for k in ("endpoint_goal_error_m","tracking_rms_m","requested_margin_nm","clipped_updates")}
        comparisons.append(row)
    compare=matched.short.ref.compare
    checks={}
    for label in ("versus_matched","versus_unchanged"):
        checks[label]=compare([(r["plant_hz"],{n:None if (v:=r[label][n]["endpoint_goal_error_m"]) is None else v*1e6
                                             for n in names}) for r in comparisons])[0]
    return fb.bc.seal(dict(schema="daedalus.bc_gravity_transfer.v1",unchanged_sha256=SOURCE_SHA,
        matched_sha256=unchanged["matched_file_sha256"],split="development",task_id=pair["task_id"],
        pair_id=pair["pair_id"],goal_base_m=goal,plant_sha256=key,gravity_model_sha256=key,
        mass_and_velocity_model_sha256=unchanged["controller_design_sha256"],
        checkpoint_sha256=unchanged["checkpoint_sha256"],trajectory_sha256=unchanged["trajectory_sha256"],
        control_hz=fb.HZ,plant_hz=[192,384],tolerance_um=matched.short.ref.TOL_UM,cases=cases,comparisons=comparisons,
        endpoint_refinement=compare([(r["plant_hz"],r["endpoints_um"]) for r in comparisons])[0],
        contrast_refinement=checks,
        scope="Requests use M4(q) times feedback acceleration plus C4(q,v)v plus G3(q), clipped before the "
              "unchanged 3 mm physical model. Frozen 4 mm joint references at the initial development origin. "
              "Rigid sampled feedback, zero payload, no friction or physical validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
