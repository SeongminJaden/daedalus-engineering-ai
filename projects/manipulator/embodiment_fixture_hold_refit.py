"""Exploratory causal refit at hold onset on the previously failing development transfer."""
import json
import numpy as np

from .embodiment_fixture_early import estimate, history_digest, quantized_history
from .embodiment_fixture_hold_oracle import HOLD_MATRIX_SHA
from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_phase_hold import verify_transfer
from .embodiment_fixture_second_hold import TASK, threshold_history
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen


def hold_fit(arm,rows,*,velocity_phase=0.):
    if velocity_phase not in (0.,.5):
        raise ValueError("Expected zero or half-step velocity origin")
    fields={"start_s","end_s","q_rad","qd_rad_s","applied_nm"}
    if len(rows)!=49:
        raise ValueError("Expected 49 delayed encoder states")
    for tick,row in enumerate(rows,143):
        if (set(row)!=fields or abs(row["start_s"]-(tick-1)/96)>1e-12 or abs(row["end_s"]-tick/96)>1e-12
                or not np.isfinite([row["start_s"],row["end_s"]]).all()):
            raise ValueError("Expected the causal window ending at tick 191")
        for key in ("q_rad","qd_rad_s","applied_nm"):
            v=np.asarray(row[key])
            if v.shape!=(6,) or not np.isfinite(v).all() or (key=="applied_nm" and np.max(np.abs(v))>10):
                raise ValueError("Invalid delayed encoders or applied torque")
    fit=estimate(arm,quantized_history(rows,0.,velocity_phase),intervals=INTERVALS)
    return dict(**fit,raw_history_sha256=history_digest(rows),update_index=192,update_s=2.)


def study():
    matrix=frozen("embodiment-fixture-hold-matrix-v1.json",HOLD_MATRIX_SHA)
    prior,=(r for r in matrix["second_baseline"] if r["velocity_phase"]==0.)
    if matrix["split"]!="development" or prior["criterion"]["ever_qualified"]:
        raise ValueError("Expected frozen failed baseline hold")
    result=case("task_jacobian",role="baseline",task_id=TASK,include_hold=True,
                early_fit=(INTERVALS,estimate_delayed),hold_fit=hold_fit)
    verify_transfer(prior,result)
    if result["hold_samples"][0]!=prior["hold_samples"][0]:
        raise ValueError("Hold boundary state differs")
    return dict(schema="daedalus.fixture_hold_refit.v1",task_id=TASK,role="baseline",split="development",
                velocity_phase=0.,control_sha256=HOLD_MATRIX_SHA,original_transfer_verified=True,
                prior={k:prior[k] for k in ("criterion","fit","at_4s","at_2s")},
                refit=dict(**result,**threshold_history(result["hold_samples"])),included_in_policy_scores=False,
                scope="Targeted exploratory hold-onset update after a tick-49 fit. The 48 completed delayed "
                      "intervals end at tick 191. A failed hold fit retains the previous controller mass. "
                      "Original rigid commands and hidden plant stay fixed. No oracle or reserved scoring.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
