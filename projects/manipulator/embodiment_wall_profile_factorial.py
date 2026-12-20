"""Complete the station 01 binary geometry assignment study for predictor, torque and estimator."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_pair as pair

PAIR_SHA = "2f955e554387c31235525c5fc95c9662954fbdafed1eb96424b16bb0377a4d26"
NEW = ("predictor_estimator","torque_estimator")
PAIRS = (("fully_biased","estimator_only"),("predictor_only",NEW[0]),("torque_only",NEW[1]),("paired","matched"))


def replay(args):
    name,vector=args
    if name not in NEW:
        raise ValueError("Unknown geometry assignment")
    return pair.bias.prior.pilot.simulate(len(vector),wall_mm=5.94,indicated_mm=5.92,adoption_fractions=vector,
        predictor_matches_physical=name==NEW[0],torque_matches_physical=name==NEW[1],estimator_matches_physical=True)


def compare_histories(runs, cells):
    comparisons=[]
    for before,after in PAIRS:
        effect=pair.difference(runs[after],cells[after],runs[before],cells[before])
        if effect["prefix_matches"] is False:
            raise ValueError("Estimator-only contrast changed the pre-update history")
        comparisons.append(dict(before=before,after=after,**effect))
    return comparisons


def study():
    ref=pair.bias.prior.ref
    old=ref.frozen("embodiment-wall-profile-pair-v1.json",PAIR_SHA)
    sources=old["source_sha256"]
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",sources["limits"])
    archives={"paired":old}
    for name,stem,key in (("fully_biased","bias-negative","fully_biased"),("estimator_only","estimator","estimator_only"),
                          ("predictor_only","predictor","five"),("torque_only","torque","torque_only"),("matched","screen","matched")):
        archives[name]=ref.frozen(f"embodiment-wall-profile-{stem}-v1.json",sources[key])
    vectors=[c["fractions"] for c in old["cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(replay,[(name,v) for name in NEW for v in vectors]))
    rows=[]
    for i,vector in enumerate(vectors):
        runs={name:a["cases"][i]["trial"] for name,a in archives.items()}
        fresh={name:trials[j*len(vectors)+i] for j,name in enumerate(NEW)}
        runs.update(fresh)
        cells=pair.prior.summarize(runs,control)
        if any(cells[k]!=v for k,v in old["cases"][i]["comparison"].items()):
            raise ValueError("Prior control summaries differ")
        rows.append(dict(fractions=vector,new_trials=fresh,comparison=cells,estimator_effects=compare_histories(runs,cells)))
    models=dict(old["model_walls_mm"])
    models.update({name:dict(estimator=5.94,predictor=5.94 if name==NEW[0] else 5.92,
                             torque=5.94 if name==NEW[1] else 5.92) for name in NEW})
    return dict(schema="daedalus.wall_profile_factorial.v1",source_sha256={"pair":PAIR_SHA,**sources},
                split=old["split"],task_id=old["task_id"],task_sha256=old["task_sha256"],actual_wall_mm=5.94,velocity_phase=0.,
                model_walls_mm=models,nominal_nm_rad=old["nominal_nm_rad"],required_margin_nm_rad=old["required_margin_nm_rad"],
                tracking_cap_m=old["tracking_cap_m"],displacement_limit_m=old["displacement_limit_m"],cases=rows,
                scope="Binary geometry assignments at one station, physical wall and encoder phase. "
                      "Estimator effects compare trajectories with matching pre-adoption histories, with closed-loop feedback thereafter.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
