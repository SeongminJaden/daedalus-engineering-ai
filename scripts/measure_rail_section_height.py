"""Measure vertical rail sections on the full workcell and its isolated derivative."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def section(parts, x, z):
    """Pair top and bottom at each identical ray before reducing a 4 by 4 patch."""
    top, _ = depth_map(parts, [x, .8, z], 1, 1, .0005, (4, 4))
    reverse, _ = depth_map(parts, [x, .8, z], 1, -1, .0005, (4, 4))
    bottom = -reverse
    hit = np.isfinite(top) & np.isfinite(bottom)
    if not hit.all():
        raise ValueError("Expected each probe to intersect the named rail")
    paired = top - bottom > 1e-9
    result = dict(top_mm=float(1000*np.median(top)), paired_rays=int(paired.sum()),
                  coincident_rays=int((~paired).sum()))
    # Opposing first hits can land on the same face of an open return.
    # A complete section requires two distinct surface heights on all 16 rays.
    if paired.all():
        result.update(bottom_mm=float(1000*np.median(bottom)), thickness_mm=float(1000*np.median(top-bottom)),
                      midplane_mm=float(500*np.median(top+bottom)))
    return result


def contact_ownership(rail, bench, x, z):
    """Look for rail-bottom and bench-top returns in the nominal contact band."""
    target = [x, .74, z]
    reverse, _ = depth_map(rail, target, 1, -1, .0005, (4, 4))
    top, _ = depth_map(bench, target, 1, 1, .0005, (4, 4))
    bottom = -reverse
    rail_face = np.abs(bottom - .740) <= .001
    bench_face = np.abs(top - .740) <= .001
    both = rail_face & bench_face
    gaps = (bottom[both] - top[both]) * 1e6
    return dict(both=int(both.sum()), rail_only=int((rail_face & ~bench_face).sum()),
                bench_only=int((~rail_face & bench_face).sum()), neither=int((~rail_face & ~bench_face).sum()),
                paired_gap_um=[float(gaps.min()), float(gaps.max())] if gaps.size else None)


def boundary_counts(mesh):
    """Count edge incidences after identifying vertices at identical XYZ coordinates."""
    _, inverse = np.unique(mesh.vertices, axis=0, return_inverse=True)
    faces = inverse[mesh.faces]
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    return dict(triangles=len(faces), boundary_edges=int(sum(counts == 1)),
                edges_with_more_than_two_faces=int(sum(counts > 2)))


def compare(directory, job, *, bench_contact=False):
    if job == 405:
        expected = json.loads((DATA / "roller-web-405-visibility.json").read_text())["sha256"]
        stem = "roller-12"
    else:
        record = json.loads((DATA / "workcell-web-400.json").read_text())["geometry"]
        expected = {k: record[k]["sha256"] for k in ("source", "export")}
        stem = "workcell"
    rows = []
    topology = {}
    for asset, filename in (("source", stem+".glb"), ("export", stem+"_glb.low.glb")):
        path = directory / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[asset]:
            raise ValueError("Unexpected rail assembly geometry")
        scene = trimesh.load_scene(path, process=False)
        meshes = [(m.metadata["name"], m) for m in scene.dump()]
        if bench_contact:
            topology[asset] = {name: boundary_counts(mesh) for name, mesh in meshes
                               if name in ("rail-0", "rail-1", "bench")}
            bench = [item for item in meshes if item[0] == "bench"]
            if len(bench) != 1:
                raise ValueError("Expected one bench mesh for the contact inspection")
        for side, z in enumerate((.015, -.415)):
            name = f"rail-{side}"
            rail = [item for item in meshes if item[0] == name]
            if len(rail) != 1:
                raise ValueError(f"Expected one mesh named {name}")
            for x in np.arange(0, 1.151, .05):
                measure = contact_ownership(rail, bench, x, z) if bench_contact else section(rail, x, z)
                rows.append(dict(asset=asset, rail=name, x_m=round(float(x), 6), z_m=z, **measure))
    result = dict(job=job, sha256=expected, pitch_mm=.5, patch_shape=[4, 4], sections=rows)
    if bench_contact:
        result.update(contact_y_mm=740., half_band_mm=1., topology=topology)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("roller", nargs="?", type=Path)
    parser.add_argument("--bench-contact", action="store_true", help="Inspect the rail/bench interface in job 400 only")
    args = parser.parse_args()
    if args.bench_contact and args.roller or not args.bench_contact and not args.roller:
        parser.error("Supply just the workcell for --bench-contact, or both directories for thickness")
    result = (compare(args.workcell, 400, bench_contact=True) if args.bench_contact
              else [compare(args.workcell, 400), compare(args.roller, 405)])
    print(json.dumps(result, allow_nan=False))
