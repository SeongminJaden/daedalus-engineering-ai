"""Same two-second sampled dwell protocol with zero and half-step estimator velocity origins."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_hold_dwell import DWELL_TICKS, POSITION_LIMIT_M, SCORE_HZ, SPEED_LIMIT_M_S, extended_hold
from .embodiment_mass_swap import PAIR_SHA256, ROOT, ROLES, source

SHIFTED_SHA256 = "37fe5466aef49a59cfe01ae58c9928afdb15b57811a8ed5e7e9335e0c2580ebe"


def unshifted(role):
    prior = source()[role]
    return extended_hold(prior, prior["estimation"]["mass_kg"])


def phase_summary(row,phase):
    samples = row["samples"]
    end = samples[-1] if samples and samples[-1]["tick"]==192 else None
    valid = row["transfer_matches_archive"] and row["first_hold_second_matches_archive"]
    return dict(velocity_phase=phase,role=row["role"],mass_kg=row["mass_kg"],status=row["status"],
                reaches_4s=end is not None,verified_against_prior=valid,criterion=row["criterion"],
                passed_sampled_task=bool(valid and end is not None and row["status"]=="completed" and row["criterion"]["ever_qualified"]),
                at_4s=end,minimum_torque_margin_nm=row["minimum_torque_margin_nm"],
                clip_counts=row["clip_counts"],stop_joints=row["stop_joints"])


def study():
    raw = (ROOT/"embodiment-hold-dwell-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHIFTED_SHA256:
        raise ValueError("Shifted dwell archive digest mismatch")
    prior = json.loads(raw)
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(unshifted,ROLES))
    comparison = []
    for row in cases:
        same_arm = next(r for r in prior["cases"] if r["design_sha256"]==row["design_sha256"] and r["role"]==row["role"])
        comparison.extend((phase_summary(row,0.),phase_summary(same_arm,.5)))
    return dict(schema="daedalus.phase_dwell.v1",unshifted_pair_sha256=PAIR_SHA256,shifted_dwell_sha256=SHIFTED_SHA256,
                controller_hz=96,plant_hz=192,score_hz=SCORE_HZ,physical_payload_kg=.55,transfer_model_kg=.5,
                transfer_s=2.,hold_s=2.,position_phase=0.,position_limit_m=POSITION_LIMIT_M,speed_limit_m_s=SPEED_LIMIT_M_S,
                dwell_s=DWELL_TICKS/SCORE_HZ,unshifted_cases=cases,comparison=comparison,
                scope="Exploratory sampled dwell at either velocity origin. Times are seconds from start of transfer. "
                      "Terminal error and residence at the last sample are reported separately from ever meeting the criterion.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
