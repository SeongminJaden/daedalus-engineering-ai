"""Screen axial force plus unsymmetric bending on the synthetic APP forearm."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from scripts import review_app_grating_stress as stress

# Axial tension in N and signed first moments of axial stress in N m.
LOADS = ((100., 1., 0.), (-100., 1., 0.), (100., 0., 1.), (100., 1., 1.))


def extremes(section, outer, axial_n, moments):
    if isinstance(axial_n, bool) or not isinstance(axial_n, (float, int)) or not math.isfinite(axial_n):
        raise ValueError("Expected finite axial force")
    m = np.asarray(moments, dtype=float)
    if m.shape != (2,) or not np.isfinite(m).all():
        raise ValueError("Expected two finite bending resultants")
    area = section["area_m2"]
    if not math.isfinite(area) or area <= 0:
        raise ValueError("Invalid section area")
    matrix = np.array([[section["iz_m4"], section["iyz_m4"]],
                       [section["iyz_m4"], section["iy_m4"]]])
    if not np.isfinite(matrix).all() or np.linalg.eigvalsh(matrix)[0] <= 0:
        raise ValueError("Invalid section inertia")
    gradient = np.linalg.solve(matrix, m)
    values = (np.asarray(outer)-section["centroid_yz_m"])@gradient + axial_n/area
    low, high = int(np.argmin(values)), int(np.argmax(values))
    return dict(min_pa=float(values[low]), max_pa=float(values[high]),
                min_witness_yz_m=np.asarray(outer)[low].tolist(),
                max_witness_yz_m=np.asarray(outer)[high].tolist(),
                peak_abs_pa=float(max(abs(values[low]), abs(values[high]))))


def compare(candidate):
    # Existing screen validates the pinned source and supported sections.
    evidence = stress.compare(candidate)
    bending = stress.bending
    a, b = bending.mesh(bending.tube.build()), bending.mesh(candidate)
    length, _, _, _ = bending.tube.dimensions()
    rows = []
    for fraction in (.23, .51, .79):
        x = fraction*length
        sa, pa = stress.at(a, x)
        sb, pb = stress.at(b, x)
        for force, y, z in LOADS:
            before, after = extremes(sa, pa, force, (y, z)), extremes(sb, pb, force, (y, z))
            rows.append(dict(x_m=x, axial_n=force, first_moments_nm=[y, z], source=before, returned=after,
                             relative_peak_change=after["peak_abs_pa"]/before["peak_abs_pa"]-1))
    return dict(schema="daedalus.app_grating_combined_load.v1", source_sha256=evidence["source_sha256"],
                output_sha256=evidence["output_sha256"], rows=rows, service_result_verified=False,
                scope="Linear axial stress plus bending at three sampled sections under illustrative loads. "
                      "No torsion, shear, buckling, material qualification or measured robot load.")


def review(bundle, receipt, cloud, returned, as_of):
    bound = stress.review(bundle, receipt, cloud, returned, as_of)
    if bound["status"] != "declared_bound":
        return dict(status="review_required", blockers=bound.get("blockers", []), measurement=None)
    return dict(status="declared_bound", run_id=bound["run_id"], cloud_run_id=bound["cloud_run_id"],
                settings_sha256=bound["settings_sha256"], measurement=compare(returned),
                evidence_authenticity_verified=False, spending_authorized=False)


def controls():
    return dict(schema="daedalus.app_grating_combined_load_controls.v1", synthetic=True,
                cases={k: compare(blob) for k, blob in
                       (("identity", stress.bending.tube.build()),
                        ("rotated_10deg", stress.bending.rotated_control()))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    a = p.parse_args()
    if a.controls:
        result = controls()
    else:
        if not a.plan_as_of:
            p.error("APP review requires --plan-as-of")
        b, r, c, out = a.app
        if out.stat().st_size > stress.bending.MAX_BYTES:
            p.error("Return exceeds local size limit")
        result = review(json.loads(b.read_bytes()), json.loads(r.read_bytes()), c.read_bytes(),
                        out.read_bytes(), a.plan_as_of)
    print(json.dumps(result, indent=2, allow_nan=False))
