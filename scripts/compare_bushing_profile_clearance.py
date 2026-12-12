"""Measure fixed-axis pin clearance on the bushing tilt-control meshes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_triangle_counts import preserve_profile
from scripts.measure_bushing_entry_depth import entry_bracket
from scripts.measure_bushing_probe_tilt import bushings
from scripts.measure_workcell_bores import measure
from scripts.measure_workcell_depth import face_clearance
from scripts.select_clearance_mesh import minimum_radius


def registration_entry(triangles, center, radius_mm, error_mm):
    # The union of all allowed pin cross sections is a disk of radius R + error.
    top, bottom = .790, .747
    travel = entry_bracket(triangles, center, radius_mm + error_mm, top, bottom)
    result = dict(earliest_contact_travel_mm=travel)
    if travel is None:
        return result
    tip_y = top - travel[1] / 1000
    hit = face_clearance(triangles, center, tip_y, top)
    toward = np.asarray(hit["witness_xyz_m"])[[0, 2]] - center
    distance = np.linalg.norm(toward)
    offset = toward * (min(error_mm / 1000, distance) / distance) if distance else toward
    replay = face_clearance(triangles, center + offset, tip_y, top)
    result.update(witness_axis_offset_xz_mm=(1000 * offset).tolist(),
                  witness_radial_margin_um=1000 * (replay["radius_mm"] - radius_mm))
    return result


def compare(source, mixed, isolated, *, recenter=False, full_depth=False, entry=False,
            seat_depths_mm=(), registration=False, bottom_entry=False):
    if any(not np.isfinite(d) or not 0 < d <= 40 for d in seat_depths_mm):
        raise ValueError("Seat depth must be positive and at most 40 mm")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "6545ebe344f24aa4ec8674245e9aa051c92cdf354dd0d0783d65c48933ab528c":
        raise ValueError("Expected the frozen job 415 source")
    original = trimesh.load_scene(source, process=False).to_mesh()
    center = np.array([.8, -.55])  # Nominal bushing-3-0 center in workcell XZ.
    pin_radius_mm = 9.98
    meshes = {"source": original, "profile_814": preserve_profile(original, 814),
              "profile_2638": preserve_profile(original, 2638),
              "job_400": bushings(mixed)["bushing-3-0"],
              "job_415": trimesh.load_scene(isolated, process=False).to_mesh()}
    direction, datum = (-1, .746) if bottom_entry else (1, .787)
    face = direction * datum
    rows = {}
    for label, mesh in meshes.items():
        sections = measure(mesh, [center])
        radii = {y: values[0] for y, values in sections.items()}
        if any(value is None for value in radii.values()):
            raise ValueError(f"Could not resolve two closed contours for {label}")
        rows[label] = dict(triangles=len(mesh.faces), bore_radius_mm_by_y_m=radii,
                           minimum_sampled_clearance_um=(min(radii.values())-pin_radius_mm)*1000)
        if registration:
            rows[label]["registration"] = registration_entry(mesh.triangles, center, pin_radius_mm, .1)
        if seat_depths_mm:
            triangles = mesh.triangles * [1, direction, 1]
            rows[label]["seats"] = []
            for depth in seat_depths_mm:
                clearance = face_clearance(triangles, center, face - depth / 1000, face + .003)
                witness = np.asarray(clearance["witness_xyz_m"]) * [1, direction, 1]
                radius = clearance["radius_mm"]
                rows[label]["seats"].append(dict(depth_mm=depth, limiting_diameter_mm=2 * radius,
                                                  radial_margin_um=1000 * (radius - pin_radius_mm),
                                                  witness_xyz_m=witness.tolist()))
        if entry:
            rows[label]["contact_travel_bracket_mm"] = entry_bracket(
                mesh.triangles, center, radius_mm=pin_radius_mm, top=.790, bottom=.747)
        if recenter:
            result, = measure(mesh, [center], gauge_mm=pin_radius_mm)
            if result is None:
                raise ValueError(f"Could not bound translated gauge for {label}")
            lower, upper = result["achieved_mm"], result["upper_mm"]
            offset = result["witness_offset_xz_mm"]
            # A rejected trial radius is an upper bound, even when the
            # convex-hull relaxation was loose for a nonconvex contour.
            for _ in range(12):
                if upper-lower <= .0001:
                    break
                trial_radius = (lower+upper)/2
                trial, = measure(mesh, [center], gauge_mm=trial_radius)
                if trial["achieved_mm"] > lower:
                    lower, offset = trial["achieved_mm"], trial["witness_offset_xz_mm"]
                if trial["outcome"] == "excluded":
                    upper = trial_radius
                if trial["outcome"] == "unresolved":
                    break
            rows[label]["translated_axis"] = dict(pin_outcome=result["outcome"], feasible_radius_mm=lower,
                                                  upper_radius_mm=upper, feasible_offset_xz_mm=offset)
        if full_depth:
            projected = mesh.triangles[:, :, [0, 2]] - center
            radius_mm = 1000*minimum_radius(projected)
            rows[label]["full_depth_fixed_radial_clearance_um"] = 1000*(radius_mm-pin_radius_mm)
            if recenter:
                translated_radius_mm = 1000*minimum_radius(projected-np.asarray(offset)/1000)
                rows[label]["full_depth_at_section_witness_clearance_um"] = 1000*(translated_radius_mm-pin_radius_mm)
    protocol = {"travel_y_m": [.790, .747]} if entry else {}
    if registration:
        protocol.update(axis_error_radius_mm=.1, travel_y_m=[.790, .747], seat_datum_y_m=.787)
    if seat_depths_mm:
        protocol.update(seat_datum_y_m=datum, approach_start_y_m=datum + direction * .003)
    return dict(**protocol, sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (source, mixed, isolated)},
                pin_diameter_mm=2*pin_radius_mm, axis_xz_m=center.tolist(), results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "mixed", "isolated"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--recenter", action="store_true", help="Search for one lateral offset across all three sections")
    parser.add_argument("--full-depth", action="store_true", help="Measure the cylinder against all projected mesh faces")
    parser.add_argument("--entry", action="store_true", help="Bracket first contact on descent from Y=0.790 m")
    parser.add_argument("--seat-depth-mm", type=float, nargs="+", default=(), help="Insertion depths from the selected source face")
    parser.add_argument("--bottom-entry", action="store_true", help="Measure seat depths from the lower face")
    parser.add_argument("--registration", action="store_true", help="Bracket earliest contact over a 0.1 mm radial axis error disk")
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.mixed, args.isolated, recenter=args.recenter, full_depth=args.full_depth, entry=args.entry, seat_depths_mm=args.seat_depth_mm, registration=args.registration, bottom_entry=args.bottom_entry), indent=2))
