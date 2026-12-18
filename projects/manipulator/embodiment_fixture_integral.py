"""Compare per-axis time-integrated torque balance against interval-wise fitting on panel row 01."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_refit_stations import FIRST, PHASES, ROLES, ROOT, RULE_SHA256, run

CONTROL_SHA256 = "1b42d92962db2a6cb67399612e0db998b6d04329f5ac5af085ec558db5fcbcff"


def controls():
    raw = (ROOT/"embodiment-fixture-refit-stations-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTROL_SHA256:
        raise ValueError("Frozen station archive digest mismatch")
    archive = json.loads(raw)
    if archive["rule_sha256"] != RULE_SHA256:
        raise ValueError("Frozen control protocol mismatch")
    return {(r["role"],r["early_velocity_phase"]):r for r in archive["cases"] if r["task_id"]==FIRST}


def compact(row):
    keys = ("status","elapsed_s","stop_joints","clip_counts","peak_requested_nm","first_fit","hold_fit",
            "transfer_position_rms_m","transfer_orientation_rms_rad","criterion","at_4s","passed_sampled_task")
    return {k:row[k] for k in keys}


def compare(prior,row):
    for key in ("role","task_sha256","design_sha256","first_fit","transfer_position_rms_m","transfer_orientation_rms_rad"):
        if row[key]!=prior[key]:
            raise ValueError("First fit, transfer or identity differs before the intervention")
    if row["hold_fit"]["raw_history_sha256"]!=prior["hold_fit"]["raw_history_sha256"]:
        raise ValueError("Different pre-hold evidence")
    return dict(role=row["role"],velocity_phase=prior["early_velocity_phase"],task_sha256=row["task_sha256"],
                design_sha256=row["design_sha256"],intervalwise=compact(prior),integrated=compact(row))


def case(key):
    role,p = key
    prior = controls()[key]
    row = run((role,True),early_phase=p,hold_phase=p,task_id=FIRST,sum_over_time=True,
              expected_prehold_sha256=prior["hold_fit"]["raw_history_sha256"])
    return compare(prior,row)


def study():
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases=list(pool.map(case,[(r,p) for r in ROLES for p in PHASES]))
    return dict(schema="daedalus.fixture_integral.v1",split="development",task_id=FIRST,
                intervalwise_control_sha256=CONTROL_SHA256,control_rule_sha256=RULE_SHA256,
                estimator="Compute the original midpoint inverse-dynamics regression in each of 48 quantized intervals. "
                "Sum both sides times interval duration separately for six joints, divide by window duration, and "
                "fit the same bounded scalar mass. Sensitivity and residual are RMS over six joint time averages.",
                first_update_tick=13,hold_update_tick=192,position_phase=0.,common_velocity_phases=list(PHASES),cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
