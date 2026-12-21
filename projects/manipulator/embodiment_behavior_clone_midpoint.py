"""Second-order midpoint replay with held sampled feedback on a development pair."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_refinement as ref

SOURCE = "embodiment-behavior-clone-refinement-v1.json"
SOURCE_SHA = "328ff82fd57fba574a417d6409101f8756acaccf9a04299fd16fd1ea67596b4d"


def study():
    parent = ref.fb.dynamics.load(SOURCE,SOURCE_SHA)
    if parent["parent_file_sha256"] != ref.SOURCE_SHA or parent["tolerance_um"] != ref.TOL_UM:
        raise ValueError("Frozen reference or tolerance changed")
    names = ("teacher","learned")
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs = dict(zip(names,pool.map(ref.additional_runs,names,["explicit_midpoint"]*2),strict=True))
    endpoints=[]
    differences=[]
    for i,hz in enumerate((192,384)):
        vals={}
        diff={}
        for name in names:
            current = runs[name][i]
            old = parent["new_runs"][name][i]
            if current["plant_dt_s"]!=old["plant_dt_s"] or current["plant_dt_s"]!=1/hz:
                raise ValueError("Plant steps differ")
            value = current["endpoint_goal_error_m"]
            vals[name] = None if value is None else value*1e6
            prior = old["endpoint_goal_error_m"]
            diff[name] = None if value is None or prior is None else (value-prior)*1e6
        endpoints.append((hz,vals))
        differences.append(dict(plant_hz=hz,midpoint_minus_euler_endpoint_um=diff))
    comparison = ref.compare(endpoints)[0]
    return ref.fb.bc.seal(dict(schema="daedalus.bc_midpoint.v1",source_file_sha256=SOURCE_SHA,
        pair_id=parent["pair_id"],design_sha256=parent["design_sha256"],task_id=parent["task_id"],
        checkpoint_sha256=parent["checkpoint_sha256"],trajectory_sha256=parent["trajectory_sha256"],
        split="development",control_hz=ref.fb.HZ,plant_hz=[192,384],integrator="explicit_midpoint",
        tolerance_um=ref.TOL_UM,runs=runs,successive_refinement=comparison,method_comparison=differences,
        scope="Each midpoint stage uses the same clipped output torque held from the preceding 48 Hz update. "
              "Both policies use their own fixed reference on the same reference arm and development task. "
              "Successive step agreement tests numerical sensitivity on this pair; exact solutions and "
              "hardware performance are unassessed."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
