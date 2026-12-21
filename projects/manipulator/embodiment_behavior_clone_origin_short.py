"""Complete the two-origin development comparison with the shorter reference geometry."""
import json
from concurrent.futures import ProcessPoolExecutor

from . import embodiment_behavior_clone_short as prior

fb = prior.fb
NAMES = ("teacher", "learned")
SHORT = "embodiment-behavior-clone-short-v1.json"
SHORT_SHA = "c68b9adf825289b9e9b2667208d514e733be36e9c597d20e56fe493d34d843b4"
ORIGIN = "embodiment-behavior-clone-origin-v1.json"
ORIGIN_SHA = "a228fe858ceeb9c598159f2159ad28f135fa663a1278565adcdfc629429dac77"


def registered():
    shorter = fb.dynamics.load(SHORT, SHORT_SHA)
    origin = fb.dynamics.load(ORIGIN, ORIGIN_SHA)
    paths = fb.dynamics.load(fb.dynamics.SOURCE, fb.dynamics.SOURCE_SHA)
    if (origin["previous_task_id"] != shorter["task_id"] or origin["task_id"] == shorter["task_id"]
            or origin["previous_pair_id"] != shorter["reference_pair_id"]
            or not all(doc["checkpoint_sha256"] == fb.bc.CHECKPOINT_SHA and doc["split"] == "development"
                       for doc in (paths, origin, shorter))):
        raise ValueError("Development assignment or checkpoint mismatch")
    pair, = [p for p in paths["pairs"] if p["task_id"] == origin["task_id"] and
             p["design_sha256"] == shorter["short_design_sha256"] and p["forearm_change_m"] == -.02]
    return shorter, origin, pair


def run(name):
    _, origin, pair = registered()
    return prior.run_pair(pair, origin["goal_base_m"], name)


def subtract(a,b):
    return None if a is None or b is None else a-b


def study():
    shorter, origin, pair = registered()
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs = dict(zip(NAMES,pool.map(run,NAMES),strict=True))
    rows=[]
    for i,hz in enumerate((192,384)):
        endpoints={}
        for arm,records in (("reference",origin["runs"]),("short",runs)):
            endpoints[arm]={}
            for name in NAMES:
                e=records[name][i]["endpoint_goal_error_m"]
                endpoints[arm][name]=None if e is None else e*1e6
        first=shorter["comparisons"][i]
        if first["plant_hz"]!=hz:
            raise ValueError("Sampling mismatch")
        previous=first["contrasts_um"]
        other=prior.contrasts(endpoints["reference"],endpoints["short"])
        changes={k:subtract(other[k],previous[k]) for k in ("short_minus_reference_teacher",
                 "short_minus_reference_learned","interaction")}
        rows.append(dict(plant_hz=hz,previous_endpoints_um=first["endpoints_um"],other_endpoints_um=endpoints,
                         previous_contrasts_um=previous,other_contrasts_um=other,
                         other_minus_previous_contrasts_um=changes))
    refinements={}
    for key in ("other_contrasts_um","other_minus_previous_contrasts_um"):
        refinements[key]={}
        for k,v in rows[1][key].items():
            change=subtract(v,rows[0][key][k])
            refinements[key][k]=dict(change_um=change,within_tolerance=None if change is None else abs(change)<=prior.ref.TOL_UM)
    return fb.bc.seal(dict(schema="daedalus.bc_origin_short.v1",previous_short_file_sha256=SHORT_SHA,
        reference_origin_file_sha256=ORIGIN_SHA,knots_file_sha256=fb.dynamics.SOURCE_SHA,
        checkpoint_sha256=fb.bc.CHECKPOINT_SHA,task_id=pair["task_id"],previous_task_id=shorter["task_id"],
        pair_id=pair["pair_id"],design_sha256=pair["design_sha256"],goal_base_m=origin["goal_base_m"],
        trajectory_sha256={n:pair["policies"][n]["trajectory_sha256"] for n in NAMES},split="development",
        control_hz=fb.HZ,tolerance_um=prior.ref.TOL_UM,runs=runs,comparisons=rows,
        short_endpoint_refinement=prior.ref.compare([(r["plant_hz"],r["other_endpoints_um"]["short"]) for r in rows])[0],
        contrast_refinements=refinements,scope="Geometry-specific joint references on two development origins. "
        "Each interaction is the shortening effect for the clone minus the shortening effect for the teacher. "
        "The difference between interactions measures how this contrast changes with origin. "
        "The 2 µm checks compare successive plant steps on these inputs, without a hardware error bound."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
