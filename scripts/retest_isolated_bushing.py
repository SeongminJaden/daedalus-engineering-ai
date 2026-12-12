"""Compare a returned isolated bushing against job 415 and its frozen source."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_entry_depth import entry_bracket
from scripts.measure_bushing_probe_tilt import tilt
from scripts.measure_workcell_bores import measure
from scripts.select_clearance_mesh import minimum_radius


def assess(path, mesh, tilt_center):
    center = np.array([.8, -.55])
    sections = measure(mesh, [center])
    radii = [values[0] for values in sections.values()]
    if len(radii) != 3 or any(value is None or not np.isfinite(value) for value in radii):
        raise ValueError("Three closed bore sections in the original coordinate frame are required")
    angles = tilt(mesh, tilt_center)
    if len(angles) != 16 or not np.isfinite(angles).all():
        raise ValueError("Expected 16 finite tilt measurements")
    radius = 1000*minimum_radius(mesh.triangles[:, :, [0, 2]] - center)
    # Both approaches start 3 mm outside a nominal face and span the whole part.
    travel = {}
    for side, direction, start, stop in (("top", 1, .790, .743), ("bottom", -1, -.743, -.790)):
        triangles = mesh.triangles * np.array([1, direction, 1])
        travel[side] = entry_bracket(triangles, center, radius_mm=9.98, top=start, bottom=stop)
    return dict(first_contact_travel_mm=travel, full_depth_clearance_um=1000*(radius-9.98), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), triangles=len(mesh.faces),
                max_tilt_deg=float(angles.max()), sites_above_5_deg=int((angles > 5).sum()),
                minimum_sampled_clearance_um=1000*(min(radii)-9.98))


def compare(directory, candidate):
    context = json.loads((directory/"bushing-web-415-context.json").read_text())
    archived = json.loads((directory/"bushing-web-415-profile-clearance.json").read_text())
    full_depth = json.loads((directory/"bushing-web-415-full-depth.json").read_text())
    source_path = directory/"isolated-bushing-415-source.glb"
    source_mesh = trimesh.load_scene(source_path, process=False).to_mesh()
    tilt_center = source_mesh.bounds.mean(axis=0)[[0, 2]]
    source = assess(source_path, source_mesh, tilt_center)
    if source["sha256"] != context["source"]["sha256"]:
        raise ValueError("Source geometry differs from the archived input")
    baseline = context["isolated"]
    if not all(baseline["sha256"] == r["sha256"]["bushing-3-0_glb.low.glb"] for r in (archived, full_depth)):
        raise ValueError("Archived tilt and clearance measurements refer to different exports")
    result = assess(candidate, trimesh.load_scene(candidate, process=False).to_mesh(), tilt_center)
    original_clearance = archived["results"]["job_415"]["minimum_sampled_clearance_um"]
    original_full = full_depth["results"]["job_415"]["full_depth_fixed_radial_clearance_um"]
    return dict(reference_job=415, source=source, baseline_sha256=baseline["sha256"],
                candidate=result, same_bytes_as_job_415=result["sha256"] == baseline["sha256"],
                change_vs_415=dict(max_tilt_deg=result["max_tilt_deg"]-baseline["maximum_deg"],
                                   full_depth_clearance_um=result["full_depth_clearance_um"]-original_full,
                                   minimum_sampled_clearance_um=result["minimum_sampled_clearance_um"]-original_clearance),
                passes=dict(tilt=result["sites_above_5_deg"] == 0,
                            full_depth_pin_clearance=result["full_depth_clearance_um"] > 0,
                            sampled_pin_clearance=result["minimum_sampled_clearance_um"] > 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.evidence, args.candidate), indent=2, allow_nan=False))
