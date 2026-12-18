"""Fixed 50:50 causal mass blending for two explicitly selected development controls."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_hold_refit import INTERVALS, hold_fit, verify_transfer
from .embodiment_fixture_live_mass import estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_refit_first import SECOND_SHA
from .embodiment_fixture_second_hold import threshold_history
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen

FIRST_SHA="c94947c82cb036593295972a61fa5d7b395cffc2ac9926bdb378904bab7e8aaf"
CELLS=(("panel_rows-02","baseline",0.),("panel_rows-01","candidate",.5))


def blend(early,late):
    a,b=early["mass_kg"],late["mass_kg"]
    if a is None or b is None:
        return dict(status="unavailable_pair",mass_kg=None,late_fit=late)
    return dict(status="equal_weight",mass_kg=(a+b)/2,late_fit=late)


def trial(cell):
    if cell not in CELLS:
        raise ValueError("Unexpected development case")
    return development_trial(cell)


def development_trial(cell,*,plant_sample=None):
    task,role,phase=cell
    if task not in ("panel_rows-01","panel_rows-02") or role not in ("baseline","candidate") or phase not in (0.,.5):
        raise ValueError("Unknown development case")
    first={}
    def early(arm,history):
        first.update((estimate_delayed if phase==0. else fit_shifted)(arm,history))
        return first
    def at_hold(arm,history):
        return blend(first,hold_fit(arm,history,velocity_phase=phase))
    return case("task_jacobian",role=role,task_id=task,include_hold=True,
                early_fit=(INTERVALS,early),hold_fit=at_hold,plant_sample=plant_sample)


def compare(control,cell,r):
    task,role,phase=cell
    if control["split"]!="development" or control["task_id"]!=task:
        raise ValueError("Unexpected archived development station")
    old,=(c for c in control["cases"] if c["role"]==role and c["velocity_phase"]==phase)
    full=old["refit"]
    verify_transfer(full,r)
    if r["hold_samples"][0]!=full["hold_samples"][0] or r["hold_fit"]["late_fit"]!=full["hold_fit"]:
        raise ValueError("Hold entry or independently reproduced late estimate differs")
    return dict(task_id=task,role=role,velocity_phase=phase,transfer_and_fits_verified=True,
                        early_only=dict(criterion=old["prior_criterion"],at_4s=old["prior_at_4s"]),
                        late_only=dict(criterion=full["criterion"],at_4s=full["at_4s"]),
                        blended=r,**threshold_history(r["hold_samples"]))


def study():
    controls={task:frozen(name,sha) for task,name,sha in (
        ("panel_rows-01","embodiment-fixture-refit-first-v1.json",FIRST_SHA),
        ("panel_rows-02","embodiment-fixture-refit-matrix-v1.json",SECOND_SHA))}
    results=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for (task,role,phase),r in zip(CELLS,pool.map(trial,CELLS),strict=True):
            results.append(compare(controls[task],(task,role,phase),r))
    return dict(schema="daedalus.fixture_refit_blend.v1",split="development",cases=results,early_weight=.5,
                late_weight=.5,first_station_control_sha256=FIRST_SHA,second_station_control_sha256=SECOND_SHA,
                included_in_policy_scores=False,scope="Targeted two-condition exploratory comparison. Two "
                      "independent delayed encoder/torque windows, no actual mass used in the estimator. "
                      "A missing estimate leaves the existing controller mass unchanged. Rigid simulated holds.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
