"""Row-02 hold refit at matching early/late quantization origins on both development arms."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from .embodiment_fixture_hold_matrix import CANDIDATE_SECOND
from .embodiment_fixture_hold_refit import HOLD_MATRIX_SHA, INTERVALS, TASK, hold_fit, verify_transfer
from .embodiment_fixture_live_mass import estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_second_hold import threshold_history
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen

REFIT_SHA="10bfd546b055f58f820596c72cb98f6a2f515e65019e92c3808603b9ac0681f8"
NEW=(("candidate",0.),("candidate",.5),("baseline",.5))


def trial(cell):
    role,phase=cell
    if cell not in NEW:
        raise ValueError("Expected an unmeasured row-02 cell")
    return case("task_jacobian",role=role,task_id=TASK,include_hold=True,
                early_fit=(INTERVALS,estimate_delayed if phase==0. else fit_shifted),
                hold_fit=partial(hold_fit,velocity_phase=phase))


def assess(prior,result):
    verify_transfer(prior,result)
    if prior["hold_samples"][0]!=result["hold_samples"][0]:
        raise ValueError("Hold-entry state differs")
    before,after=[row["criterion"]["ever_qualified"] for row in (prior,result)]
    outcome={(True,True):"retained_pass",(False,True):"recovered",(True,False):"lost_pass",(False,False):"remained_failed"}
    return dict(dwell_change=outcome[before,after],prior_criterion=prior["criterion"],prior_at_4s=prior["at_4s"],
                original_transfer_verified=True,refit=result,
                **threshold_history(result["hold_samples"]))


def study():
    matrix=frozen("embodiment-fixture-hold-matrix-v1.json",HOLD_MATRIX_SHA)
    candidate=frozen("embodiment-fixture-second-hold-v1.json",CANDIDATE_SECOND)
    old=frozen("embodiment-fixture-hold-refit-v1.json",REFIT_SHA)
    if (candidate["split"],candidate["task_id"],old["split"],old["task_id"],old["control_sha256"])!=(
            "development",TASK,"development",TASK,HOLD_MATRIX_SHA):
        raise ValueError("Unexpected frozen row-02 control")
    prior={(role,r["velocity_phase"]):r for role,rows in (("baseline",matrix["second_baseline"]),
                                                            ("candidate",candidate["cases"])) for r in rows}
    runs={("baseline",0.):old["refit"]}
    with ProcessPoolExecutor(max_workers=3) as pool:
        runs.update(zip(NEW,pool.map(trial,NEW),strict=True))
    rows=[dict(role=k[0],velocity_phase=k[1],**assess(prior[k],r)) for k,r in sorted(runs.items())]
    return dict(schema="daedalus.fixture_refit_matrix.v1",task_id=TASK,split="development",cases=rows,
                candidate_hold_sha256=CANDIDATE_SECOND,control_matrix_sha256=HOLD_MATRIX_SHA,
                reused_baseline_zero_sha256=REFIT_SHA,included_in_policy_scores=False,
                scope="Three new continuations and one frozen baseline zero-origin refit. Both updates use the same "
                      "declared estimator velocity origin in each cell. Compare each against its own frozen single-fit "
                      "transfer and hold. Synthetic row-02 development comparison; no oracle or reserved scoring.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
