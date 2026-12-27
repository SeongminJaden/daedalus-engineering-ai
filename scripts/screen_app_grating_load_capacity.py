"""Compute illustrative linear bending load multipliers from sampled APP stress."""
import argparse
import json
import math
from pathlib import Path

from scripts import review_app_grating_stress as stress


def capacity(measurement, allowable_pa):
    if (isinstance(allowable_pa, bool) or not isinstance(allowable_pa, (int, float))
            or not math.isfinite(allowable_pa) or allowable_pa <= 0):
        raise ValueError("Expected a positive finite axial stress allowable")
    if measurement.get("schema") != "daedalus.app_grating_bending_stress.v1":
        raise ValueError("Expected sampled bending stress")
    rows = measurement["rows"]
    if not rows:
        raise ValueError("No sampled stress evidence")
    results = []
    for row in rows:
        limits = {}
        for key in ("source", "returned"):
            peak = row[key]["peak_abs_pa"]
            if not isinstance(peak, (int, float)) or isinstance(peak, bool) or not math.isfinite(peak) or peak <= 0:
                raise ValueError("Invalid peak stress")
            limits[key] = allowable_pa / peak
        results.append(dict(x_m=row["x_m"], stress_first_moments_nm=row["stress_first_moments_nm"],
                            load_multiplier=limits, relative_capacity_change=limits["returned"]/limits["source"]-1))
    governing = {key: min(results, key=lambda r: r["load_multiplier"][key]) for key in ("source", "returned")}
    return dict(schema="daedalus.app_grating_load_capacity.v1", allowable_pa=allowable_pa,
                source_sha256=measurement["source_sha256"], output_sha256=measurement["output_sha256"],
                rows=results, governing=governing,
                scope="Linear scaling of the prescribed illustrative bending resultants at sampled sections. "
                      "The allowable is user supplied. No material qualification, buckling or hardware capacity is established.")


def review(bundle, receipt, cloud, returned, as_of, allowable_pa):
    bound = stress.review(bundle, receipt, cloud, returned, as_of)
    if bound["status"] != "declared_bound":
        return dict(status="review_required", blockers=bound.get("blockers", []), measurement=None)
    return dict(status="declared_bound", run_id=bound["run_id"], cloud_run_id=bound["cloud_run_id"],
                settings_sha256=bound["settings_sha256"], measurement=capacity(bound["measurement"], allowable_pa),
                evidence_authenticity_verified=False, spending_authorized=False)


def controls(allowable_pa):
    return dict(schema="daedalus.app_grating_load_capacity_controls.v1", synthetic=True,
                cases={k: capacity(v, allowable_pa) for k, v in
                       (("identity", stress.compare(stress.bending.tube.build())),
                        ("rotated_10deg", stress.compare(stress.bending.rotated_control())))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--allowable-pa", type=float, required=True)
    p.add_argument("--plan-as-of")
    a = p.parse_args()
    if a.controls:
        result = controls(a.allowable_pa)
    else:
        if not a.plan_as_of:
            p.error("APP review requires --plan-as-of")
        b, r, c, out = a.app
        if out.stat().st_size > stress.bending.MAX_BYTES:
            p.error("Return exceeds local size limit")
        result = review(json.loads(b.read_bytes()), json.loads(r.read_bytes()), c.read_bytes(),
                        out.read_bytes(), a.plan_as_of, a.allowable_pa)
    print(json.dumps(result, indent=2, allow_nan=False))
