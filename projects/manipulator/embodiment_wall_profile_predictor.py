"""Compare five geometry assignments on a single physical wall and station."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_wall_profile_estimator import bias, matrix

ESTIMATOR_SHA = "e8ca98740bf0f22ac85301a9eb3cc6d03452787eba3dcc5c29a65bfce1427921"
TORQUE_SHA = "a3e5333855d232556e45d2c08be1a1e992a5c0c114740c247f6aa63e146e134e"


def replay(vector):
    return bias.prior.pilot.simulate(len(vector), wall_mm=5.94, indicated_mm=5.92,
                                     predictor_matches_physical=True, adoption_fractions=vector)


def summarize(runs, control):
    biased = runs["fully_biased"]
    comparison = {}
    for name, trial in runs.items():
        if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"] != biased["forearm_mass_kg"]:
            raise ValueError("Different physical forearm masses")
        row = matrix.cell(0 if name=="matched" else -20,trial,control)
        # Multiple component-specific readings are labeled by the geometry assignment.
        row.pop("reading_error_um")
        row.pop("indicated_mm")
        comparable = trial["prefix_count"] == biased["prefix_count"] == 98
        comparison[name] = dict(**row, fit_mass_kg=trial["run"]["fit"]["mass_kg"] if trial["run"]["fit"] else None,
                                prefix_matches_fully_biased=(trial["prefix_sha256"] == biased["prefix_sha256"])
                                if comparable else None)
    return comparison


def study():
    sources = {"matched":("screen",bias.upper.LOWER_SHA), "fully_biased":("bias-negative",matrix.NEGATIVE_SHA),
               "estimator_only":("estimator",ESTIMATOR_SHA), "torque_only":("torque",TORQUE_SHA)}
    archives = {k:bias.prior.ref.frozen(f"embodiment-wall-profile-{name}-v1.json",digest)
                for k,(name,digest) in sources.items()}
    control=bias.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",bias.prior.CONTROL_SHA)
    vectors=[c["fractions"] for c in archives["fully_biased"]["cases"]]
    for name,archive in archives.items():
        if archive["task_sha256"] != bias.prior.pilot.TASK_SHA or archive["velocity_phase"] != 0.:
            raise ValueError("Different station or phase")
        if [c["profile"]["fractions"] if name=="matched" else c["fractions"] for c in archive["cases"]] != vectors:
            raise ValueError("Different frozen profiles")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(replay,vectors))
    a,b=trials
    shared=a["prefix_count"]==b["prefix_count"]==98
    if shared and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Different histories or fits before adoption")
    cases=[]
    for i,trial in enumerate(trials):
        runs={name:archive["cases"][i]["trial"] for name,archive in archives.items()}
        runs["predictor_only"]=trial
        cases.append(dict(fractions=vectors[i],trial=trial,comparison=summarize(runs,control)))
    models=("predictor","torque","estimator")
    return dict(schema="daedalus.wall_profile_predictor.v1",split="development",task_id=bias.prior.pilot.TASK,
                task_sha256=bias.prior.pilot.TASK_SHA,velocity_phase=0.,actual_wall_mm=5.94,
                model_walls_mm={name:{model:5.94 if name in ("matched",model+"_only") else 5.92 for model in models}
                                for name in runs},
                source_sha256={**{k:v[1] for k,v in sources.items()},"limits":bias.prior.CONTROL_SHA},
                nominal_nm_rad=control["common_nominal_nm_rad"],required_margin_nm_rad=bias.prior.pilot.FLOOR,
                tracking_cap_m=bias.prior.TRACKING_CAP,displacement_limit_m=control["displacement_limit_m"],
                common_predictor_corrected_prefix_and_fit_verified=shared,cases=cases,
                scope="Five discrete model assignments. Changed predicted state may alter the pre-fit history. "
                      "One development station and zero phase; sampled one-way structural estimates.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
