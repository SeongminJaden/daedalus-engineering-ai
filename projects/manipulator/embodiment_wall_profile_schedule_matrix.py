"""Complete station 01 endpoint evidence for the exact frozen retimed profile."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_schedule as schedule

SCHEDULE_SHA="f4ddfb18e454b57d8dd7aa57ff263a60549807ca804c49e62696290e23fd42db"
FRESH=(("matched",.5),("torque_only",0.))
phase=schedule.phase


def replay(cell,*,fractions):
    if cell==FRESH[0]:
        return phase.replay("matched",fractions=fractions)
    if cell!=FRESH[1]:
        raise ValueError("Only the two untested combinations may be replayed")
    return phase.bias.prior.pilot.simulate(len(fractions),wall_mm=5.94,adoption_fractions=fractions,
                                           indicated_mm=5.92,torque_matches_physical=True,velocity_phase=0.)


def compare(name,origin,old,trial,control):
    verified=old["prefix_count"]==trial["prefix_count"]==98
    if verified and (old["prefix_sha256"]!=trial["prefix_sha256"] or old["run"]["fit"]!=trial["run"]["fit"]):
        raise ValueError("Different pre-adoption history or fit for paired schedules")
    def score(run):
        cell=phase.prior.factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,run,control)
        cell.pop("reading_error_um")
        cell.pop("indicated_mm")
        return cell
    return dict(assignment=name,velocity_phase=origin,verified_prefix_and_fit=verified,
                source="new_replay" if (name,origin) in FRESH else "frozen_replay",
                profile_B=score(old),retimed=score(trial))


def study():
    ref=phase.bias.prior.ref
    design=ref.frozen("embodiment-wall-profile-schedule-v1.json",SCHEDULE_SHA)
    src=design["source_sha256"]
    prior=ref.frozen("embodiment-wall-profile-assignment-phase-v1.json",src["phase"])
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",src["limits"])
    baseline={}
    for c in prior["cases"]:
        name=c["assignment"]
        baseline[name,.5]=c["half_trial"]
        stem="screen" if name=="matched" else "torque"
        runs=ref.frozen(f"embodiment-wall-profile-{stem}-v1.json",src[name])["cases"]
        baseline[name,0.],=(r["trial"] for r in runs if r.get("profile",r)["fractions"]==prior["fractions"])
    frozen={(c["assignment"],c["velocity_phase"]):c["trial"] for c in design["cases"]}
    if set(frozen).intersection(FRESH) or set(frozen).union(FRESH)!=set(baseline):
        raise ValueError("Unexpected frozen comparison cells")
    fractions=design["selected"]["fractions"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        fresh=dict(zip(FRESH,pool.map(partial(replay,fractions=fractions),FRESH),strict=True))
    all_trials={**frozen,**fresh}
    rows=[compare(n,p,old,all_trials[n,p],control) for (n,p),old in sorted(baseline.items())]
    return dict(schema="daedalus.wall_profile_schedule_matrix.v1",source_sha256={"schedule":SCHEDULE_SHA,**src},
                split=design["split"],task_id=design["task_id"],task_sha256=design["task_sha256"],
                actual_wall_mm=design["actual_wall_mm"],nominal_nm_rad=design["nominal_nm_rad"],loss_fraction=design["loss_fraction"],
                required_margin_nm_rad=design["required_margin_nm_rad"],tracking_cap_m=design["tracking_cap_m"],
                displacement_limit_m=design["displacement_limit_m"],mass_cap_kg=design["mass_cap_kg"],
                model_walls_mm=design["model_walls_mm"],fractions=fractions,profile_B_fractions=prior["fractions"],
                new_trials=[dict(assignment=n,velocity_phase=p,trial=t) for (n,p),t in fresh.items()],
                cases=rows,pass_counts={k:sum(r[k]["passed"] for r in rows) for k in ("profile_B","retimed")},
                scope="Two model assignments and two encoder origins at one development station and physical wall. "
                      "The screened schedule is frozen. Results use sampled rigid motion and one-way structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
