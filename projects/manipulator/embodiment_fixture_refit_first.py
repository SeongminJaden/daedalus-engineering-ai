"""Repeat unchanged two-fit protocol at panel row 01; report all eight paired outcomes."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from .embodiment_fixture_hold_matrix import BASELINE_FIRST, CANDIDATE_HOLD_SHA
from .embodiment_fixture_refit_matrix import INTERVALS, assess, estimate_delayed, fit_shifted, hold_fit
from .embodiment_fixture_slope_tracking import TASK, case
from .embodiment_fixture_wrench import frozen

SECOND_SHA="364ce359411987af1b770f2d83e7219ef3bc6574b3f2aa98d5932e6b4fc4cc79"
CELLS=tuple((role,phase) for role in ("baseline","candidate") for phase in (0.,.5))


def trial(cell):
    if cell not in CELLS:
        raise ValueError("Unexpected reference or estimator origin")
    role,phase=cell
    return case("task_jacobian",role=role,task_id=TASK,include_hold=True,
                early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted),
                hold_fit=partial(hold_fit,velocity_phase=phase))


def comparison(task,r):
    original,current=r["prior_at_4s"],r["refit"]["at_4s"]
    keys=("position_norm_m","angle_rad")
    return dict(task_id=task,role=r["role"],velocity_phase=r["velocity_phase"],dwell_change=r["dwell_change"],
                before_confirmed_s=r["prior_criterion"]["first_confirmed_s"],
                after_confirmed_s=r["refit"]["criterion"]["first_confirmed_s"],
                before={k:original[k] for k in keys} if original is not None else None,
                after={k:current[k] for k in keys} if current is not None else None,
                change={k:current[k]-original[k] for k in keys} if original is not None and current is not None else None)


def summarize(rows):
    result={}
    for key in ("position_norm_m","angle_rad"):
        valid=[r for r in rows if r["change"] is not None]
        metric=dict(paired_endpoints=len(valid),increased=sum(r["change"][key]>0 for r in valid),
                    decreased=sum(r["change"][key]<0 for r in valid))
        for field in ("before","after","change"):
            worst=max(valid,key=lambda r:r[field][key],default=None)
            metric["max_"+field]=None if worst is None else dict(value=worst[field][key],
                         **{k:worst[k] for k in ("task_id","role","velocity_phase")})
        result[key]=metric
    return result


def study():
    second=frozen("embodiment-fixture-refit-matrix-v1.json",SECOND_SHA)
    if second["task_id"]!="panel_rows-02" or second["split"]!="development":
        raise ValueError("Unexpected second-station controls")
    prior={}
    for role,name,sha in (("baseline","baseline-hold",BASELINE_FIRST),("candidate","phase-hold",CANDIDATE_HOLD_SHA)):
        source=frozen("embodiment-fixture-"+name+"-v1.json",sha)
        if (source["task_id"],source["role"],source["split"])!=(TASK,role,"development"):
            raise ValueError("Mismatched first-station hold")
        prior.update({(role,r["velocity_phase"]):r for r in source["cases"]})
    with ProcessPoolExecutor(max_workers=4) as pool:
        first=[dict(role=k[0],velocity_phase=k[1],**assess(prior[k],r)) for k,r in zip(CELLS,pool.map(trial,CELLS),strict=True)]
    rows=[comparison(task,r) for task,cases in ((TASK,first),(second["task_id"],second["cases"])) for r in cases]
    return dict(schema="daedalus.fixture_refit_first.v1",task_id=TASK,split="development",cases=first,comparisons=rows,
                endpoint_summary=summarize(rows),baseline_control_sha256=BASELINE_FIRST,candidate_control_sha256=CANDIDATE_HOLD_SHA,
                second_station_sha256=SECOND_SHA,included_in_policy_scores=False,
                scope="Four new row-01 continuations and four archived row-02 refits. Original transfer and hold "
                      "entry replayed before comparing. Observed endpoint and dwell comparisons over two related "
                      "synthetic stations, without oracle or reserved scoring.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
