"""Compare opposite controller wall-reading errors on the fixed station 02 plant and support."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_fixture_section_wall_reading import ZERO_SHA, transfer, compare

LOW_SHA = "7d4f431e53fc942b454d20da4258973111f1c701bcf7db6e151746e9e9bbb72d"


def replay(design):
    updates, nominal = design
    case = transfer.measure(6.10, controller_wall_mm=6.12, velocity_phase=0.,
                            support=float(Fraction(nominal)*9/10), task_id=transfer.TASK,
                            adoption_updates=updates)
    return transfer.summarize(case, updates, nominal)


def symmetry(matched, low, high):
    left, right = (compare(matched,r) for r in (low,high))
    a,b = (r["low_minus_matched"] for r in (left,right))
    metrics = {}
    if a is not None and b is not None:
        for key in a:
            x,y = a[key],b[key]
            metrics[key]=dict(low_minus_matched=x,high_minus_matched=y,
                              signed_midpoint_shift=(x+y)/2 if x is not None and y is not None else None,
                              high_minus_low=y-x if x is not None and y is not None else None)
    return dict(updates=matched["updates"],metrics=metrics,matched_pass=matched["joint_pass"],
                low_pass=low["joint_pass"],high_pass=high["joint_pass"],
                same_fit_timing_verified=left["same_fit_timing_verified"] and right["same_fit_timing_verified"],
                same_high_and_matched_raw_history=right["same_raw_history_across_readings"])


def study():
    matched=transfer.ref.frozen("embodiment-fixture-section-wall-transfer-v1.json",ZERO_SHA)
    low=transfer.ref.frozen("embodiment-fixture-section-wall-reading-v1.json",LOW_SHA)
    designs=transfer.frozen_ratings()
    if low["matched_sha256"]!=ZERO_SHA or (matched["indicated_mm"],low["indicated_mm"])!=(6.1,6.08):
        raise ValueError("Incompatible baseline archives")
    for d in (matched,low):
        if (d["actual_mm"],d["velocity_phase"],d["task_sha256"],d["station01_resize_sha256"])!=(
                6.10,0.,transfer.TASK_SHA,transfer.SOURCE) or [
                (r["updates"],r["nominal_nm_rad"]) for r in d["cases"]]!=designs:
            raise ValueError("Unmatched task, wall or schedule")
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(replay,designs))
    a,b=rows
    prefix=a["prefit_prefix_count"]==b["prefit_prefix_count"]==98
    if prefix and (a["prefit_prefix_sha256"]!=b["prefit_prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("High-reading pre-adoption states or fit differ")
    return dict(schema="daedalus.fixture_section_wall_symmetry.v1",split="development",task_id=transfer.TASK,
                task_sha256=transfer.TASK_SHA,matched_sha256=ZERO_SHA,low_sha256=LOW_SHA,station01_resize_sha256=transfer.SOURCE,
                actual_mm=6.10,indicated_mm=6.12,velocity_phase=0.,required_margin_nm_rad=transfer.FLOOR,
                loss_fraction=.1,budget_m=matched["budget_m"],common_prefit_history_and_fit_verified=prefix,cases=rows,
                comparisons=[symmetry(m,l,h) for m,l,h in zip(matched["cases"],low["cases"],rows,strict=True)],
                scope="Signed midpoint shift is the average of the two perturbed responses minus the matched "
                      "response. Zero denotes equal and opposite signed changes at the two sampled offsets. "
                      "One simulated development station and origin, one-way structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
