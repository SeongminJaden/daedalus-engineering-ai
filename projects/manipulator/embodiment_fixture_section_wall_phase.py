"""Paired station 02 half-step encoder-origin transfer at frozen station 01 support ratings."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from . import embodiment_fixture_section_wall_transfer as transfer

ZERO_SHA = "11ead7851a97146f410876bfd0be83940c1df6b221e653ac2eb7b4416c21070a"


def replay(design):
    updates, nominal = design
    case = transfer.measure(6.10, matched_controller=True, velocity_phase=.5,
                            support=float(Fraction(nominal)*9/10), task_id=transfer.TASK,
                            adoption_updates=updates)
    return transfer.summarize(case, updates, nominal)


def paired(zero, half):
    if any(half[k] != zero[k] for k in ("updates","nominal_nm_rad","evaluated_peak_support_nm_rad")):
        raise ValueError("Unmatched schedule or support rating")
    comparable = zero["prefit_prefix_count"] == half["prefit_prefix_count"] == 98
    if comparable and zero["prefit_prefix_sha256"] != half["prefit_prefix_sha256"]:
        raise ValueError("Physical pre-adoption trajectories differ")
    fits = [r["run"]["fit"] for r in (zero,half)]
    fit_comparable = all(f is not None for f in fits)
    if fit_comparable and any(fits[0][k] != fits[1][k] for k in
                              ("raw_history_sha256","update_index","first_sample_s","last_sample_s","intervals")):
        raise ValueError("Delayed observations or fit timing differ")
    complete = zero["complete"] and half["complete"]
    delta = {}
    if complete:
        for k, get in [
                ("transfer_rms_m",lambda r:r["rigid_metrics"]["transfer_rms_m"]),
                ("terminal_position_m",lambda r:r["run"]["at_4s"]["position_norm_m"]),
                ("peak_displacement_m",lambda r:r["peaks"]["displacement_m"]["displacement_m"]),
                ("effective_margin_nm_rad",lambda r:r["effective_margin_nm_rad"])]:
            a, b = get(zero), get(half)
            delta[k] = b-a if a is not None and b is not None else None
    return dict(updates=half["updates"], common_prefix_verified=comparable,
                common_raw_fit_history_and_timing_verified=fit_comparable,
                zero_joint_pass=zero["joint_pass"], half_joint_pass=half["joint_pass"],
                half_minus_zero=delta if complete else None)


def study():
    zero = transfer.ref.frozen("embodiment-fixture-section-wall-transfer-v1.json", ZERO_SHA)
    designs = transfer.frozen_ratings()
    if zero["task_sha256"] != transfer.TASK_SHA or zero["station01_resize_sha256"] != transfer.SOURCE or [
            (c["updates"],c["nominal_nm_rad"]) for c in zero["cases"]] != designs:
        raise ValueError("Unexpected zero-origin reference")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(replay, designs))
    pairs = [paired(z,h) for z,h in zip(zero["cases"],rows,strict=True)]
    a,b = rows
    fits = [r["run"]["fit"] for r in rows]
    if all(f is not None for f in fits) and fits[0] != fits[1]:
        raise ValueError("Half-origin schedules fit different payload estimates")
    return dict(schema="daedalus.fixture_section_wall_phase.v1",split="development",
                task_id=transfer.TASK,task_sha256=transfer.TASK_SHA,
                station01_resize_sha256=transfer.SOURCE,zero_origin_sha256=ZERO_SHA,
                actual_mm=6.10,indicated_mm=6.10,velocity_phase=.5,required_margin_nm_rad=transfer.FLOOR,
                loss_fraction=.1,budget_m=zero["budget_m"],cases=rows,phase_comparisons=pairs,
                scope="Only the delayed estimator velocity quantizer origin changes. Same two frozen "
                      "ratings, matched wall reading and synthetic station. Complete sampled trajectories "
                      "support a one-way structural comparison. Wall reading errors remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
