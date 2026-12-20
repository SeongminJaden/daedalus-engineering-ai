"""Evaluate both registered nominal-wall riser conditions at matched, zero-phase settings."""
import json

from .embodiment_transfer_closed_loop_extension import extend

PARENT_SHA = "4805e17a94f44e1b2808feb674a09379c0ea69f6c0c66139b6edb164bad697bd"


def measurements(case):
    trial = case.get("trial") or {}
    rigid = trial.get("rigid", {})
    complete = trial.get("sample_count") == 768 and rigid.get("completed") is True
    support = trial.get("support") or {}
    peak = (trial.get("common_support_peaks") or {}).get("displacement_m") or {}
    return dict(transfer_rms_m=rigid.get("transfer_rms_m") if complete else None,
                peak_displacement_m=peak.get("displacement_m") if complete else None,
                effective_margin_nm_rad=support.get("effective_margin_nm_rad") if complete else None)


def compare(report, *, phase=0., assignment="matched", upper=False):
    if assignment not in ("matched", "torque_only") or phase not in (0., .5):
        raise ValueError("Unsupported model assignment or phase")
    previous_wall, current_wall = (5.96, 5.98) if upper else (5.94, 5.96)
    previous_label, current_label = ("nominal", "upper") if upper else ("lower", "nominal")
    comparisons = []
    for current in report["cases"][-2:]:
        condition = current["condition"]
        if (condition["physical_wall_mm"] != current_wall or condition["assignment"] != assignment
                or condition["velocity_phase"] != phase):
            raise ValueError("Expected registered wall at requested assignment and phase")
        previous, = (r for r in report["cases"] if r["task_sha256"] == current["task_sha256"]
                     and r["condition"]["physical_wall_mm"] == previous_wall
                     and r["condition"]["assignment"] == assignment and r["condition"]["velocity_phase"] == phase)
        for c in (condition, previous["condition"]):
            wall = c["physical_wall_mm"]
            reading = wall if assignment == "matched" else round(wall - .02, 2)
            if c["torque_wall_mm"] != wall or c["predictor_and_estimator_wall_mm"] != reading:
                raise ValueError("Paired model dimensions disagree with the assignment")
        lo, hi = measurements(previous), measurements(current)
        delta = {key:hi[key]-lo[key] if hi[key] is not None and lo[key] is not None else None for key in lo}
        comparisons.append({"task_id":current["task_id"], f"{previous_label}_status":previous["status"],
                            f"{current_label}_status":current["status"],
                            f"{current_label}_minus_{previous_label}":delta})
    origin = "zero" if phase == 0 else "half"
    prefix = "upper_" if upper else ""
    return {**report, f"{prefix}{assignment}_{origin}_wall_comparison": comparisons}


def study():
    return compare(extend(5, PARENT_SHA))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
