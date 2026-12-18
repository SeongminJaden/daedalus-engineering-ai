"""Complete the two-development-station comparison of paired arms and estimator phases."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import assess, fit_shifted
from .embodiment_fixture_paired_phase import design_difference
from .embodiment_fixture_second_phase import FIRST_SHA, TASK
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen

SECOND_SHA="db541a178f457437986f261debf791d6f8020c3662eed5aef26ac75ab01c92d7"


def baseline(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step origin")
    return case("task_jacobian",task_id=TASK,role="baseline",
                early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted))


def rank(base,candidate):
    difference=design_difference(base,candidate)
    if difference is None:
        return dict(status="unassessed",lower_error=None,baseline_minus_candidate=None)
    lower={key:("candidate" if val>0 else "baseline" if val<0 else "tie") for key,val in difference.items()}
    return dict(status="evaluated",lower_error=lower,baseline_minus_candidate=difference)


def study():
    first=frozen("embodiment-fixture-paired-phase-v1.json",FIRST_SHA)
    second=frozen("embodiment-fixture-second-phase-v1.json",SECOND_SHA)
    if (first["split"],first["task_id"],second["split"],second["task_id"],second["role"],
        second["first_station_sha256"])!=("development","panel_rows-01","development",TASK,"candidate",FIRST_SHA):
        raise ValueError("Unexpected development roster")
    with ProcessPoolExecutor(max_workers=2) as pool:
        zero,half=pool.map(baseline,(0.,.5))
    stations={first["task_id"]:first["arms"],TASK:dict(candidate=second,baseline=dict(zero=zero,half=half))}
    rankings=[]
    checks=[]
    for task,arms in stations.items():
        for role,r in arms.items():
            a,b=r["zero"],r["half"]
            paired=assess(a,b)
            if (a["design_sha256"]!=first["arms"][role]["zero"]["design_sha256"] or
                (a["fit"]["update_index"],a["fit"]["first_sample_s"],a["fit"]["last_sample_s"],
                 a["fit"]["intervals"],a["fit"]["update_s"])!=(49,0.,.5,48,49/96)):
                raise ValueError("Unexpected arm identity or fit timing")
            checks.append(dict(task_id=task,role=role,**paired))
        for phase,key in ((0.,"zero"),(.5,"half")):
            rankings.append(dict(task_id=task,velocity_phase=phase,
                                 **rank(arms["baseline"][key],arms["candidate"][key])))
    return dict(schema="daedalus.fixture_phase_matrix.v1",split="development",first_station_sha256=FIRST_SHA,
                second_candidate_sha256=SECOND_SHA,second_baseline=dict(zero=zero,half=half),checks=checks,
                rankings=rankings,scope="Only two newly simulated baseline transfers. Other six outcomes frozen. "
                      "Lower observed terminal or RMS error at matched phase and task. No pooled score, "
                      "continuous trajectory guarantee, hold, or reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
