"""Compare interpolated texture coordinates on a fixed world-space height-field grid."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_app_stress_texture import digest, reference, sample, surface
from scripts.evaluate_app_surface import probe_hits


def spatial_samples(blob, *, with_image=False):
    mesh, uv, image = surface(blob)
    if len(mesh.faces) > 2_000_000:
        raise ValueError("Surface exceeds triangle budget")
    rows = []
    for x, y, hits in probe_hits(mesh):
        if not hits:
            rows.append(dict(x=x, y=y, status="missing_surface"))
            continue
        heights = np.array([hit[2] for hit in hits])
        coords = np.array([np.asarray(hit[1]) @ uv[mesh.faces[hit[0]]] for hit in hits])
        if np.ptp(heights) > 1e-9 or np.max(np.ptp(coords, axis=0)) > 1e-9:
            rows.append(dict(x=x, y=y, status="ambiguous_surface_or_uv"))
            continue
        coord = coords.mean(axis=0)
        rgb = sample(image, coord[None, :])[0]
        rows.append(dict(x=x, y=y, status="measured", height_m=float(heights.mean()),
                         uv=coord.tolist(), rgb=rgb.tolist()))
    return (rows, image) if with_image else rows


def hotspots(rows, tolerance, metric="max_rgb_error"):
    """Group adjacent failing grid probes without inferring a continuous region."""
    xs = sorted({r["x"] for r in rows})
    ys = sorted({r["y"] for r in rows})
    xi, yi = {x:i for i,x in enumerate(xs)}, {y:i for i,y in enumerate(ys)}
    bad = {(xi[r["x"]],yi[r["y"]]):r for r in rows if r.get(metric, -1) > tolerance}
    groups = []
    while bad:
        stack = [min(bad)]
        group = []
        while stack:
            key = stack.pop()
            row = bad.pop(key, None)
            if row is None:
                continue
            group.append(row)
            x,y = key
            stack.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
        groups.append(dict(probes=len(group), x_range_m=[min(r["x"] for r in group),max(r["x"] for r in group)],
                           y_range_m=[min(r["y"] for r in group),max(r["y"] for r in group)],
                           **{metric:max(r[metric] for r in group)}))
    return sorted(groups, key=lambda r:(-r["probes"],-r[metric],r["x_range_m"],r["y_range_m"]))


def compare(name, candidate, tolerance, height_tolerance_mm=.1):
    if not np.isfinite(height_tolerance_mm) or height_tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative height tolerance")
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        raise ValueError("Expected integer RGB tolerance in 0–255")
    source = reference(name)
    left = spatial_samples(source)
    right, supplied_image = spatial_samples(candidate, with_image=True)
    rows = []
    for a,b in zip(left,right,strict=True):
        row = dict(x=a["x"],y=a["y"],source_status=a["status"],supplied_status=b["status"])
        if (a["x"],a["y"]) != (b["x"],b["y"]):
            raise ValueError("Probe grids differ")
        if a["status"] == b["status"] == "measured":
            # Evaluate the supplied image at the source UV to separate image
            # changes from remapping. Signed terms can cancel in the total.
            image_at_source_uv = sample(supplied_image, np.asarray([a["uv"]]))[0]
            image_delta = image_at_source_uv - np.asarray(a["rgb"])
            mapping_delta = np.asarray(b["rgb"]) - image_at_source_uv
            height_delta = (b["height_m"]-a["height_m"])*1000
            row.update(height_delta_mm=height_delta,height_abs_error_mm=abs(height_delta),
                       uv_error=float(np.linalg.norm(np.subtract(b["uv"],a["uv"]))),
                       image_delta_rgb=image_delta.tolist(), mapping_delta_rgb=mapping_delta.tolist(),
                       max_rgb_error=float(np.max(np.abs(np.subtract(b["rgb"],a["rgb"])))))
        rows.append(row)
    paired = [r for r in rows if "max_rgb_error" in r]
    return dict(schema="daedalus.app_spatial_texture.v1",source_sha256=digest(source),
                supplied_sha256=digest(candidate),requested_probes=len(rows),paired_probes=len(paired),
                max_height_delta_mm=max((abs(r["height_delta_mm"]) for r in paired),default=None),
                max_uv_error=max((r["uv_error"] for r in paired),default=None),
                max_rgb_error=max((r["max_rgb_error"] for r in paired),default=None),
                max_image_delta=max((float(np.max(np.abs(r["image_delta_rgb"]))) for r in paired),default=None),
                max_mapping_delta=max((float(np.max(np.abs(r["mapping_delta_rgb"]))) for r in paired),default=None),
                probes_above_rgb_tolerance=sum(r["max_rgb_error"]>tolerance for r in paired),
                rgb_hotspots=hotspots(rows,tolerance),
                height_tolerance_mm=height_tolerance_mm,
                height_hotspots=hotspots(rows,height_tolerance_mm,"height_abs_error_mm"),
                tolerance_rgb_levels=tolerance,rows=rows,
                status="measured" if len(paired)==len(rows) else "review_incomplete",
                scope="Barycentric UV and height on fixed XY probes, nearest encoded RGB texels. "
                      "Signed image and mapping deltas sum to the total RGB change. "
                      "Ambiguous surfaces remain unresolved. No rendering or full-surface guarantee.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_name")
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance", type=int, required=True)
    p.add_argument("--height-tolerance-mm", type=float, default=.1,
                   help="Illustrative threshold for sampled height hotspots")
    args = p.parse_args()
    print(json.dumps(compare(args.source_name,args.candidate.read_bytes(),args.tolerance,args.height_tolerance_mm),
                     indent=2,allow_nan=False))
