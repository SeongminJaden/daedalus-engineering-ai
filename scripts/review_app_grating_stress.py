"""Screen linear-elastic bending stress on the synthetic APP forearm."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import review_app_grating_bending as bending

# Signed first moments of axial stress over (y,z), in N m.
# These are illustrative unit loads, not measured robot loads.
LOADS = ((1., 0.), (0., 1.), (1., 1.))


def stress(section, outer, moments):
    """Solve integral(y*sigma), integral(z*sigma) in the centroid frame."""
    m = np.asarray(moments, dtype=float)
    if m.shape != (2,) or not np.isfinite(m).all():
        raise ValueError("Expected two finite bending resultants")
    matrix = np.array([[section["iz_m4"], section["iyz_m4"]],
                       [section["iyz_m4"], section["iy_m4"]]])
    if not np.isfinite(matrix).all() or np.linalg.eigvalsh(matrix)[0] <= 0:
        raise ValueError("Invalid section inertia")
    gradient = np.linalg.solve(matrix, m)
    local = np.asarray(outer)-section["centroid_yz_m"]
    sigma = local@gradient
    i = int(np.argmax(np.abs(sigma)))
    return dict(peak_abs_pa=float(abs(sigma[i])), signed_peak_pa=float(sigma[i]),
                witness_yz_m=np.asarray(outer)[i].tolist(), gradient_pa_per_m=gradient.tolist())


def at(part, x):
    sec = bending.section(part, x)
    loops = bending.loops_at(part, x)
    origin = np.mean(np.concatenate(loops), axis=0)
    outer = max(loops, key=lambda p: bending.polygon_integrals(p-origin)[0])
    return sec, outer


def compare(candidate):
    source = bending.tube.build()
    pinned = json.loads((Path(__file__).resolve().parents[1] /
                         "docs/physical_ai/app-grating-tube-preflight-v1.json").read_text())["input"]["sha256"]
    if bending.tube.digest(source) != pinned:
        raise ValueError("Changed source")
    a, b = bending.mesh(source), bending.mesh(candidate)
    length, _, _, _ = bending.tube.dimensions()
    rows = []
    for fraction in (.23, .51, .79):
        x = fraction*length
        sa, pa = at(a, x)
        sb, pb = at(b, x)
        for load in LOADS:
            before, after = stress(sa, pa, load), stress(sb, pb, load)
            rows.append(dict(x_m=x, stress_first_moments_nm=list(load), source=before, returned=after,
                             relative_peak_change=after["peak_abs_pa"]/before["peak_abs_pa"]-1))
    return dict(schema="daedalus.app_grating_bending_stress.v1", source_sha256=pinned,
                output_sha256=bending.tube.digest(candidate), rows=rows, service_result_verified=False,
                scope="Linear axial stress from prescribed unit bending resultants on three sampled "
                      "convex hollow sections. No shear, torsion, buckling, material allowable or hardware result.")


def review(bundle, receipt, cloud, candidate, as_of):
    bound = bending.review(bundle, receipt, cloud, candidate, as_of)
    if bound["status"] != "declared_bound":
        return dict(status="review_required", blockers=bound.get("blockers", []), measurement=None)
    try:
        result = compare(candidate)
    except (ValueError, KeyError, TypeError, IndexError, OSError):
        return dict(status="review_required", blockers=["unsupported_section"], measurement=None)
    return dict(status="declared_bound", run_id=bound["run_id"], cloud_run_id=bound["cloud_run_id"],
                settings_sha256=bound["settings_sha256"], measurement=result,
                evidence_authenticity_verified=False, spending_authorized=False)


def controls():
    return dict(schema="daedalus.app_grating_stress_controls.v1", service_result=False,
                identity=compare(bending.tube.build()), rotated_10deg=compare(bending.rotated_control()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--identity", action="store_true")
    g.add_argument("--controls", action="store_true")
    g.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if args.controls:
        result = controls()
    elif args.identity:
        result = compare(bending.tube.build())
    else:
        if not args.plan_as_of:
            p.error("APP review requires --plan-as-of")
        bundle, receipt, cloud, returned = args.app
        if returned.stat().st_size > bending.MAX_BYTES:
            p.error("Return exceeds local size limit")
        result = review(json.loads(bundle.read_bytes()), json.loads(receipt.read_bytes()),
                        cloud.read_bytes(), returned.read_bytes(), args.plan_as_of)
    print(json.dumps(result, indent=2, allow_nan=False))
