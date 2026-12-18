"""Screen detached workcell bushings before assigning uniform-density inertia."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.measure_bushing_probe_tilt import bushings

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


ROSTER = {f"bushing-{i}-{j}" for i in range(4) for j in range(9)}


def signed_sum(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    return float(np.sum(a * np.cross(b, c)) / 6)


def screen(mesh, digits=7):
    part = mesh.copy()
    part.merge_vertices(merge_tex=True, merge_norm=True, digits_vertex=digits)
    count = np.bincount(part.edges_unique_inverse)
    boundary = part.edges_unique[count == 1]
    local = part.triangles - part.bounds.mean(axis=0)
    shift = signed_sum(local + [0., 1., 0.]) - signed_sum(local)
    row = dict(boundary_edges=len(boundary), overused_edges=int(sum(count > 2)),
               shift_delta_cm3=shift*1e6, solid=None)
    if len(boundary):
        heights = part.vertices[boundary, 1] - part.bounds[0, 1]
        row["highest_boundary_above_bottom_mm"] = float(1000*heights.max())
    if not part.is_volume or part.euler_number != 0 or part.body_count != 1:
        return row
    part.apply_translation(-part.bounds.mean(axis=0))
    row["solid"] = dict(volume_cm3=float(part.volume*1e6),
                        axial_inertia_per_mass_mm2=float(1e6*part.moment_inertia[1, 1]/part.volume))
    return row


def inspect(path, expected):
    digest = sha256(path.read_bytes()).hexdigest()
    meshes = bushings(path)
    if set(meshes) != expected:
        raise ValueError("Expected all named bushing meshes")
    return dict(sha256=digest, parts={name:screen(meshes[name]) for name in sorted(meshes)})


def study(workcell, isolated):
    work = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    single = json.loads((ROOT/"bushing-web-415-context.json").read_bytes())
    target = "bushing-3-0"
    source = ROOT/"complex-workcell-001.glb"
    control = ROOT/"isolated-bushing-415-source.glb"
    if not np.array_equal(bushings(source)[target].triangles, bushings(control)[target].triangles):
        raise ValueError("Isolated source triangles differ")
    results = {}
    for key, path, names, original in (
        ("source", source, ROSTER, work["source"]), ("workcell", workcell, ROSTER, work["export"]),
        ("control", control, {target}, single["source"]), ("isolated", isolated, {target}, single["isolated"])):
        row = inspect(path, names)
        if row["sha256"] != original["sha256"]:
            raise ValueError(f"Unexpected {key} digest")
        results[key] = row
    return dict(schema="daedalus.bushing_inertia.v1", weld_digits_m=7, shift_y_m=1., **results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", nargs=2, type=Path, metavar=("WORKCELL", "ISOLATED"))
    mode.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    result = study(*args.archive) if args.archive else inspect(args.candidate, ROSTER)
    print(json.dumps(result, indent=2, allow_nan=False))
