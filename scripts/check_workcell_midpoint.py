"""Balance entry and exit center errors without changing the measured pin direction."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings


def check(geometry, evidence, *, all_references=False):
    path = evidence / "workcell-web-400-exit-datum.json"
    baseline = json.loads(path.read_text())
    ring_path = evidence / "workcell-web-400-ring-alignment.json"
    if hashlib.sha256(ring_path.read_bytes()).hexdigest() != baseline["input_sha256"][ring_path.name]:
        raise ValueError("Expected matching ring and exit records")
    ring = json.loads(ring_path.read_text())
    parts = []
    for name in ("workcell.glb", "decoded.glb"):
        mesh_path = geometry / name
        if hashlib.sha256(mesh_path.read_bytes()).hexdigest() != ring["sha256"][name]:
            raise ValueError("Mesh hash differs from recorded ring input")
        parts.append(bushings(mesh_path))
    sites = {r["name"]: r for r in ring["bushings"]}
    e = baseline["transverse_error_um"]
    limit = baseline["datum_limit_um"]
    depth_um = 1000 * baseline["depth_mm"]
    rows = []
    def evaluate(target, ref):
        slope = np.asarray(sites[ref]["export"]["slope_xz"])
        norm = float(np.linalg.norm(slope))
        shift = -.5 * depth_um * slope
        # Place the centerline through the CAD axis at mid-depth. The most
        # stretched transverse error points along the slope at either face.
        max_error = .5 * depth_um * norm + e * math.hypot(1., norm)
        pivot = np.asarray(sites[target]["pivot_m"]) + np.array([shift[0], 0., shift[1]]) * 1e-6
        margins = [guided_margin_um(m[target], pivot, slope, ring["diameter_mm"] / 2 + .005 + e/1000)
                   for m in parts]
        return dict(target=target, reference=ref, shift_xz_um=shift.tolist(),
                         minimum_attainable_worst_face_error_um=max_error,
                         original_margin_um=margins[0], export_margin_um=margins[1],
                         passes=max_error <= limit and min(margins) > 0)

    for site in baseline["sites"]:
        target = site["target"]
        if all_references:
            prefix = target.rsplit("-", 1)[0]
            rows.extend(evaluate(target, f"{prefix}-{i}") for i in range(9))
        else:
            rows.append(evaluate(target, site["reference"]))
    return dict(job=400, baseline_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                datum_limit_um=limit, transverse_error_um=e, od_plus_um=10, sites=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--all-references", action="store_true", help="Try each of the nine measured normals on its tray")
    args = parser.parse_args()
    print(json.dumps(check(args.geometry, args.evidence, all_references=args.all_references), indent=2, allow_nan=False))
