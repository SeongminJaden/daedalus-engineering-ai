"""Measure sampled grasp apertures on an independently authored APP fixture."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

TEETH = (.025, .045, .065, .085, .105, .125)
PLANES = tuple(sorted((*TEETH, *((a+b)/2 for a,b in zip(TEETH, TEETH[1:])))))
TOLERANCE_MM = .1


def fixture(close_m=0., omit_left_tooth=None):
    if not np.isfinite(close_m) or not 0 <= close_m <= .004:
        raise ValueError("Invalid synthetic jaw displacement")
    if omit_left_tooth is not None and (type(omit_left_tooth) is not int or not 0 <= omit_left_tooth < len(TEETH)):
        raise ValueError("Invalid tooth index")
    scene = trimesh.Scene()
    def box(extents, center):
        m = trimesh.creation.box(extents=extents)
        return m.apply_translation(center)
    scene.add_geometry(box((.08, .018, .025), (0, -.009, 0)),
                       node_name="gripper-base", geom_name="gripper-base")
    for side in (-1, 1):
        x = side * (.025 - close_m)
        parts = [box((.008, .14, .018), (x, .07, 0))]
        for index, y in enumerate(TEETH):
            if side < 0 and index == omit_left_tooth:
                continue
            parts.append(box((.003, .008, .014), (x-side*.0045, y, 0)))
        shape = trimesh.util.concatenate(parts)
        name = "jaw-left" if side < 0 else "jaw-right"
        scene.add_geometry(shape, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def apertures(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = []
    for name in scene.graph.nodes_geometry:
        matrix, geom = scene.graph[name]
        meshes.append(scene.geometry[geom].copy().apply_transform(matrix))
    if not meshes:
        raise ValueError("Empty gripper scene")
    mesh = trimesh.util.concatenate(meshes)
    rows = []
    for y in PLANES:
        segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
        spans = sorted((float(line[:, 0].min()), float(line[:, 0].max())) for line in segments)
        intervals = []
        for lo, hi in spans:
            if intervals and lo <= intervals[-1][1] + 1e-8:
                intervals[-1][1] = max(hi, intervals[-1][1])
            else:
                intervals.append([lo, hi])
        left = [v for v in intervals if v[1] < 0]
        right = [v for v in intervals if v[0] > 0]
        # A bridge crossing the midplane is a closed aperture, not an absent sample.
        crossing = any(lo <= 0 <= hi for lo, hi in intervals)
        gap = 0. if crossing else (min(v[0] for v in right)-max(v[1] for v in left)
                                   if left and right else None)
        rows.append(dict(y_m=y, gap_mm=None if gap is None else gap*1000,
                         intervals_x_m=intervals))
    return rows


def compare(candidate, source=None):
    source = fixture() if source is None else source
    rows = []
    for a, b in zip(apertures(source), apertures(candidate), strict=True):
        x, y = a["gap_mm"], b["gap_mm"]
        error = abs(x-y) if x is not None and y is not None else None
        rows.append(dict(y_m=a["y_m"], source_gap_mm=x, supplied_gap_mm=y,
                         error_mm=error, status="unresolved" if error is None else
                         "within_screen" if error <= TOLERANCE_MM else "outside_screen"))
    return dict(schema="daedalus.app_gripper_aperture.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), tolerance_mm=TOLERANCE_MM, sections=rows,
                scope="Synthetic projected jaw gaps at tooth and inter-tooth planes. No continuous clearance, "
                      "grasp stability or APP processing is established.")


def controls():
    source = fixture()
    return dict(schema="daedalus.app_gripper_aperture_controls.v1",
                identity=compare(source, source), closed=compare(fixture(.0005), source),
                missing_tooth=compare(fixture(omit_left_tooth=2), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.output and args.candidate:
        p.error("Choose a candidate or output")
    if args.output:
        with args.output.open("xb") as f:
            f.write(fixture())
        raise SystemExit(0)
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
