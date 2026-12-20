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


def compare(report, *, phase=0.):
    if phase not in (0., .5):
        raise ValueError("Unsupported matched encoder phase")
    comparisons = []
    for nominal in report["cases"][-2:]:
        condition = nominal["condition"]
        if condition["physical_wall_mm"] != 5.96 or condition["assignment"] != "matched" or condition["velocity_phase"] != phase:
            raise ValueError("Expected nominal-wall matched case at requested phase")
        lower, = (r for r in report["cases"] if r["task_sha256"] == nominal["task_sha256"]
                  and r["condition"]["physical_wall_mm"] == 5.94 and r["condition"]["assignment"] == "matched"
                  and r["condition"]["velocity_phase"] == phase)
        lo, hi = measurements(lower), measurements(nominal)
        delta = {key:hi[key]-lo[key] if hi[key] is not None and lo[key] is not None else None for key in lo}
        comparisons.append(dict(task_id=nominal["task_id"], lower_status=lower["status"],
                                nominal_status=nominal["status"], nominal_minus_lower=delta))
    field = "matched_zero_wall_comparison" if phase == 0 else "matched_half_wall_comparison"
    return {**report, field: comparisons}


def study():
    return compare(extend(5, PARENT_SHA))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
