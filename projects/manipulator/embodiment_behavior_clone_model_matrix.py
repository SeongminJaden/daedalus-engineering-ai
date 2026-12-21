"""Compare four gravity and inertia assignments on the same thin development arm."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_gravity_transfer as gravity

matched=gravity.matched
SOURCE="embodiment-behavior-clone-gravity-transfer-v1.json"
SOURCE_SHA="240d4001e79bb6150eeb9c36d783c7a240c6ff229e8f46528c6ef2b0ca52642c"
METRICS={"endpoint_um":"endpoint_goal_error_m","tracking_rms_um":"tracking_rms_m"}


def run(name):
    return matched.run(name,use_original_gravity=True)


def difference(a,b):
    return None if a is None or b is None else a-b


def effects(cells):
    """First subscript is inertia/velocity wall, second is gravity wall."""
    i4=difference(cells["34"],cells["44"])
    i3=difference(cells["33"],cells["43"])
    return dict(inertia_update_at_4mm_gravity=i4,inertia_update_at_3mm_gravity=i3,
                gravity_update_at_4mm_inertia=difference(cells["43"],cells["44"]),
                gravity_update_at_3mm_inertia=difference(cells["33"],cells["34"]),
                interaction=difference(i3,i4))


def study():
    fb=matched.fb
    g=fb.dynamics.load(SOURCE,SOURCE_SHA)
    unchanged=fb.dynamics.load(gravity.SOURCE,g["unchanged_sha256"])
    both=fb.dynamics.load(gravity.prior.SOURCE,g["matched_sha256"])
    _,_,pair,_,_,_,variant=matched.inputs()
    if (g["pair_id"]!=pair["pair_id"] or variant!=g["plant_sha256"] or
            g["trajectory_sha256"]!=unchanged["trajectory_sha256"] or g["trajectory_sha256"]!=both["source_trajectory_sha256"]):
        raise ValueError("Different physical design or joint references")
    names=("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        new=dict(zip(names,pool.map(run,names),strict=True))
    cases={"33":both["cases"],"34":new,"43":g["cases"],"44":unchanged["cases"]}
    rows=[]
    for i,hz in enumerate((192,384)):
        for name in names:
            runs={cell:r[name]["runs"][i] if r[name]["runs"] else {} for cell,r in cases.items()}
            stats={}
            for metric,key in METRICS.items():
                values={cell:None if r.get(key) is None else 1e6*r[key] for cell,r in runs.items()}
                stats[metric]=dict(values=values,effects=effects(values))
            rows.append(dict(policy=name,plant_hz=hz,status={cell:r.get("checks") for cell,r in runs.items()},metrics=stats))
    checks={}
    for name in names:
        coarse,fine=[r for r in rows if r["policy"]==name]
        checks[name]={}
        for metric in METRICS:
            a,b=(r["metrics"][metric] for r in (coarse,fine))
            changes={k:difference(v,a["effects"][k]) for k,v in b["effects"].items()}
            changes["new_run"]=difference(b["values"]["34"],a["values"]["34"])
            checks[name][metric]={k:dict(change_um=v,within_tolerance=None if v is None else abs(v)<=matched.short.ref.TOL_UM)
                                  for k,v in changes.items()}
    return fb.bc.seal(dict(schema="daedalus.bc_model_matrix.v1",gravity_only_sha256=SOURCE_SHA,
        matched_sha256=g["matched_sha256"],unchanged_sha256=g["unchanged_sha256"],split="development",
        task_id=pair["task_id"],source_pair_id=pair["pair_id"],trajectory_sha256=g["trajectory_sha256"],
        checkpoint_sha256=g["checkpoint_sha256"],plant_sha256=variant,gravity_model_sha256=g["mass_and_velocity_model_sha256"],
        mass_and_velocity_model_sha256=variant,control_hz=fb.HZ,plant_hz=[192,384],tolerance_um=matched.short.ref.TOL_UM,
        new_cases=new,comparisons=rows,refinement=checks,
        endpoint_refinement=matched.short.ref.compare([(hz,{r["policy"]:r["metrics"]["endpoint_um"]["values"]["34"]
                  for r in rows if r["plant_hz"]==hz}) for hz in (192,384)])[0],
        scope="Cell digits are controller inertia/velocity and gravity wall thicknesses in millimetres. "
              "New cell 34 uses M3 a + C3 v + G4 on the 3 mm plant. Effects are differences of unsigned "
              "endpoint distances or tracking RMS. Interaction is the change in the inertia-update effect "
              "when gravity moves from the original to the matched model. One rigid synthetic task."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
