"""Compare the same sixteen depth stencils on an isolated and a workcell bushing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_probe_tilt import bushings, face_slopes, tilt
from scripts.select_clearance_mesh import minimum_radius
from scripts.measure_roller_visibility import first_hits


def guided_margin_um(mesh, pivot, slope, pin_radius_mm):
    # Project into an orthonormal frame perpendicular to the inferred normal.
    axis = np.array([-slope[0], 1., -slope[1]])
    axis /= np.linalg.norm(axis)
    across = np.array([1., slope[0], 0.])
    across /= np.linalg.norm(across)
    basis = np.column_stack([across, np.cross(across, axis)])
    radial_m = minimum_radius((mesh.triangles - pivot) @ basis)
    return 1000 * (1000 * radial_m - pin_radius_mm)


def ring_alignments(mesh, original, pivot, *, occlusion=False, probe_shift_m=(0., 0.)):
    # Fixed phase avoids seams and keeps the sites identical for every mesh.
    angles = 2 * np.pi * (np.arange(16) + .5) / 16
    offsets = .015 * np.column_stack([np.cos(angles), np.sin(angles)])
    # Move only the inspection rays. The pin retains its original CAD pivot.
    x, z = np.asarray(pivot)[[0, 2]] + np.asarray(probe_shift_m)
    heights, _ = first_hits([("bushing", mesh)], 1, 1, x + offsets[:, 0], z + offsets[:, 1])
    if not np.isfinite(heights).all():
        raise ValueError("An inspection ray missed the bushing")
    def fit(sites):
        design = np.column_stack([offsets[sites], np.ones(len(sites))])
        slope = np.linalg.lstsq(design, heights[sites] - pivot[1], rcond=None)[0][:2]
        return dict(sites=sites.tolist(), slope_xz=slope.tolist(),
                    tilt_deg=float(np.rad2deg(np.arctan(np.linalg.norm(slope)))),
                    margin_on_own_mesh_um=guided_margin_um(mesh, pivot, slope, 9.6),
                    margin_on_source_um=guided_margin_um(original, pivot, slope, 9.6))

    record = dict(diameter_mm=19.2, pivot_m=pivot.tolist(), ring_radius_mm=15,
                  heights_y_m=heights.tolist())
    if occlusion:
        record["arcs"] = []
        for hidden in (1, 2, 4, 8):
            # Index is the first hidden site. Remaining rays wrap around the ring.
            fits = [fit((start + np.arange(hidden, 16)) % 16) for start in range(16)]
            record["arcs"].append(dict(hidden_count=hidden, trials=[
                {k: v for k, v in trial.items() if k != "sites"} for trial in fits]))
    else:
        record["fits"] = [fit(np.arange(phase, 16, step)) for step in (4, 2, 1)
                          for phase in range(step)]
    return record


def compare(source, mixed, isolated, *, guided=False, ring_plane=False, occlusion=False):
    name = "bushing-3-0"
    original = bushings(source)[name]
    center = original.bounds.mean(axis=0)[[0, 2]]
    result = {}
    for label, path, part in (("source", source, original), ("workcell", mixed, bushings(mixed)[name]),
                              ("isolated", isolated, trimesh.load_scene(isolated, process=False).to_mesh())):
        values = tilt(part, center)
        result[label] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                             triangles=len(part.faces), site_tilts_deg=values.tolist(),
                             maximum_deg=float(values.max()), sites_above_5_deg=int(np.sum(values > 5)))
        if guided or ring_plane or occlusion:
            pivot = np.array([center[0], .787, center[1]])
        if occlusion:
            result[label]["ring_occlusion"] = ring_alignments(part, original, pivot, occlusion=True)
        if ring_plane:
            result[label]["ring_plane"] = ring_alignments(part, original, pivot)
        if guided:
            slopes = face_slopes(part, center)
            result[label]["guided_pin"] = dict(
                diameter_mm=19.2, pivot_m=pivot.tolist(), span_mm=1,
                vertical_margin_um=guided_margin_um(part, pivot, [0., 0.], 9.6),
                per_site=[dict(slope_xz=slope.tolist(),
                               margin_on_own_mesh_um=guided_margin_um(part, pivot, slope, 9.6),
                               margin_on_source_um=guided_margin_um(original, pivot, slope, 9.6))
                          for slope in slopes])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "mixed", "isolated"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--guided-pin", action="store_true", help="Align a 19.2 mm pin with each measured face normal")
    parser.add_argument("--ring-plane", action="store_true", help="Fit a plane to 4, 8 or 16 annulus height samples")
    parser.add_argument("--occlusion", action="store_true", help="Remove contiguous arcs from the 16-site inspection ring")
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.mixed, args.isolated, guided=args.guided_pin, ring_plane=args.ring_plane, occlusion=args.occlusion), indent=2))
