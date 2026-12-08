"""Measure straight Y-axis gauge sweeps in the fixed M6 pilot coordinate frame.

Input is a metre-scale GLB with the bore centered at X=Z=0. Distances apply
to the supplied mesh surface. A missing or displaced part can leave this axis
clear; establish frame and geometry integrity before interpreting a fit.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from compare_beta_sections import read_mesh


def axis_distance_mm(mesh):
    """Minimum distance from the Y axis to any projected triangle."""
    minimum = float("inf")
    for start in range(0, len(mesh.faces), 8192):
        faces = mesh.faces[start:start + 8192]
        points = mesh.vertices[faces][:, :, [0, 2]] * 1000
        edges = np.roll(points, -1, axis=1) - points
        cross = points[:, :, 0] * edges[:, :, 1] - points[:, :, 1] * edges[:, :, 0]
        if np.any(np.all(cross > 0, axis=1) | np.all(cross < 0, axis=1)):
            return 0.0
        squared = np.sum(edges * edges, axis=2)
        dot = -np.sum(points * edges, axis=2)
        parameter = np.divide(dot, squared, out=np.zeros_like(dot), where=squared > 0)
        closest = points + np.clip(parameter, 0, 1)[:, :, None] * edges
        minimum = min(minimum, float(np.linalg.norm(closest, axis=2).min()))
    return minimum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    args = parser.parse_args()
    mesh, digest = read_mesh(args.glb)
    manifest = Path(__file__).resolve().parents[1] / "docs/physical_ai/geometry_pilot_001.json"
    case = next(c for c in json.loads(manifest.read_text())["cases"] if c["case_id"] == "nut_m6_001")
    checks = case["checks"]
    if checks["axis"] != "Y" or checks["center_xz_mm"] != [0, 0]:
        raise ValueError("Gauge evaluator requires the centered Y axis")
    delta_mm = (mesh.bounds - checks["reference_bounds_m"]) * 1000
    report = {"sha256": digest, "reference_sha256": case["sha256"],
              "bounds_m": mesh.bounds.tolist(), "bounds_delta_mm": delta_mm.tolist(),
              "bounds_review_threshold_mm": checks["bounds_review_threshold_mm"]}
    if np.max(np.abs(delta_mm)) > checks["bounds_review_threshold_mm"]:
        report.update(status="review_bounds", gauges=[])
        print(json.dumps(report, indent=2, allow_nan=False))
        raise SystemExit(0)
    radius = axis_distance_mm(mesh)
    results = []
    for diameter in checks["gauge_diameters_mm"]:
        margin = radius - diameter / 2
        results.append({"diameter_mm": diameter, "radial_margin_um": margin * 1000,
                        "clears": margin > 0})
    report.update(status="measured", min_axis_distance_mm=radius, gauges=results)
    print(json.dumps(report, indent=2, allow_nan=False))
