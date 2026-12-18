"""Run only missing mixed-origin diagnostics on the second panel transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_refit_phase import ROOT, TASK, ZERO_SHA256, run, source

HALF_SHA256 = "cb4e8cff3624015540f3650fa29074144c9cedce2fa8aa0b9eb120dbe4b79066"
ROLES = ("candidate","baseline")
PHASES = (0.,.5)


def diagonals():
    zero = source()
    raw = (ROOT/"embodiment-fixture-refit-phase-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HALF_SHA256:
        raise ValueError("Frozen half-phase archive digest mismatch")
    half = json.loads(raw)
    if half["task_id"]!=TASK or zero["task_id"]!=TASK or half["zero_phase_sha256"]!=ZERO_SHA256:
        raise ValueError("Mismatched diagonal archive lineage")
    records = {(r["role"],0.):r for r in zero["cases"]}
    records.update({(r["role"],.5):r["refit"] for r in half["cases"]})
    return records


def compare(control, mixed):
    keys = ("role","task_sha256","design_sha256","first_fit","at_2s","transfer_samples",
            "transfer_position_rms_m","transfer_orientation_rms_rad")
    if any(control[k]!=mixed[k] for k in keys):
        raise ValueError("Mixed-origin trial differs before hold onset")
    digest = control["hold_fit"]["raw_history_sha256"]
    if (mixed["hold_fit"].get("raw_history_sha256")!=digest or
        mixed["prehold_evidence"]["raw_history_sha256"]!=digest):
        raise ValueError("Pre-hold window differs from the frozen matching early origin")


def summary(early,hold,row):
    return dict(early_velocity_phase=early,hold_velocity_phase=hold,
                source="archived_diagonal" if early==hold else "mixed_origin_replay",
                **{k:row[k] for k in ("role","design_sha256","task_sha256","first_fit","hold_fit","status","elapsed_s",
                "stop_joints","clip_counts","peak_requested_nm","transfer_position_rms_m","transfer_orientation_rms_rad",
                "criterion","at_4s","passed_sampled_task")})


def missing(key):
    role,early,hold = key
    if role not in ROLES or (early,hold) not in ((0.,.5),(.5,0.)):
        raise ValueError("Only the two missing phase settings can be simulated")
    prior = diagonals()[role,early]
    row = run((role,True),early_phase=early,hold_phase=hold,
              expected_prehold_sha256=prior["hold_fit"]["raw_history_sha256"])
    compare(prior,row)
    return summary(early,hold,row)


def study():
    frozen = diagonals()
    keys = [(role,p,.5-p) for role in ROLES for p in PHASES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(missing,keys))
    rows.extend(summary(p,p,r) for (_,p),r in frozen.items())
    rows.sort(key=lambda r:(ROLES.index(r["role"]),r["early_velocity_phase"],r["hold_velocity_phase"]))
    return dict(schema="daedalus.fixture_refit_cross.v1",task_id=TASK,split="development",position_phase=0.,
                zero_diagonal_sha256=ZERO_SHA256,half_diagonal_sha256=HALF_SHA256,early_intervals=12,hold_intervals=48,
                controller_hz=96,plant_hz=192,score_hz=48,observation_delay_updates=1,initial_model_kg=.5,
                evaluator_physical_payload_kg=.55,scope="Mixed estimator grid origins are diagnostics on this "
                "synthetic station. Four diagonal cases reused from frozen archives.",cases=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
