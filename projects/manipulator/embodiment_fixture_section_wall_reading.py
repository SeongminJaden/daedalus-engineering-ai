"""Transfer both frozen support designs with a 6.08 mm controller reading on the 6.10 mm plant."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_fixture_section_wall_phase import ZERO_SHA, transfer

READING = 6.08


def replay(design):
    updates, nominal = design
    case = transfer.measure(6.10, controller_wall_mm=READING, velocity_phase=0.,
                            support=float(Fraction(nominal)*9/10), task_id=transfer.TASK,
                            adoption_updates=updates)
    return transfer.summarize(case, updates, nominal)


def compare(matched, low):
    if any(matched[k] != low[k] for k in ("updates","nominal_nm_rad","evaluated_peak_support_nm_rad")):
        raise ValueError("Different schedule or support")
    fits = [r["run"]["fit"] for r in (matched,low)]
    same_timing = all(f is not None for f in fits)
    if same_timing and any(fits[0][k] != fits[1][k] for k in
                           ("first_sample_s","last_sample_s","intervals","update_index","update_s")):
        raise ValueError("Different estimator timing")
    delta = None
    if matched["complete"] and low["complete"]:
        delta = {}
        for name, value in [
                ("transfer_rms_m",lambda r:r["rigid_metrics"]["transfer_rms_m"]),
                ("terminal_position_m",lambda r:r["run"]["at_4s"]["position_norm_m"]),
                ("peak_displacement_m",lambda r:r["peaks"]["displacement_m"]["displacement_m"]),
                ("effective_margin_nm_rad",lambda r:r["effective_margin_nm_rad"])]:
            before, after = value(matched), value(low)
            delta[name] = after-before if before is not None and after is not None else None
    return dict(updates=low["updates"],matched_joint_pass=matched["joint_pass"],low_joint_pass=low["joint_pass"],
                same_fit_timing_verified=same_timing,low_minus_matched=delta,
                same_raw_history_across_readings=fits[0]["raw_history_sha256"]==fits[1]["raw_history_sha256"]
                if same_timing else None)


def study():
    matched = transfer.ref.frozen("embodiment-fixture-section-wall-transfer-v1.json", ZERO_SHA)
    designs = transfer.frozen_ratings()
    if (matched["task_sha256"],matched["station01_resize_sha256"],matched["velocity_phase"]) != (
            transfer.TASK_SHA,transfer.SOURCE,0.) or [(r["updates"],r["nominal_nm_rad"]) for r in matched["cases"]] != designs:
        raise ValueError("Incorrect reference task, origin or ratings")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(replay, designs))
    a,b = rows
    prefix = a["prefit_prefix_count"] == b["prefit_prefix_count"] == 98
    if prefix and (a["prefit_prefix_sha256"] != b["prefit_prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Low-reading schedules have different pre-adoption histories")
    return dict(schema="daedalus.fixture_section_wall_reading.v1",split="development",task_id=transfer.TASK,
                task_sha256=transfer.TASK_SHA,matched_sha256=ZERO_SHA,station01_resize_sha256=transfer.SOURCE,
                actual_mm=6.10,indicated_mm=READING,velocity_phase=0.,required_margin_nm_rad=transfer.FLOOR,
                loss_fraction=.1,budget_m=matched["budget_m"], common_prefit_history_and_fit_verified=prefix,cases=rows,
                comparisons=[compare(m,l) for m,l in zip(matched["cases"],rows,strict=True)],
                scope="One station 02 reading error and one encoder origin. The indicated wall enters the controller, "
                      "predictor and estimator, so histories can differ between readings before adoption. Structural "
                      "displacements are sampled one-way estimates on the actual 6.10 mm simulated plant.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
