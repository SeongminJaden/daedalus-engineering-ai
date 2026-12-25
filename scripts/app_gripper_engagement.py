"""Measure jaw height overlap independently of the projected aperture."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.app_gripper_aperture import PLANES, digest, fixture
from scripts.prepare_animated_slide import encode, parse

SCREEN_MM = .1


def sections(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = []
    for name in ("jaw-left", "jaw-right"):
        if name not in scene.graph.nodes_geometry:
            raise ValueError("Missing named jaw")
        transform, geom = scene.graph[name]
        meshes.append(scene.geometry[geom].copy().apply_transform(transform))
    rows = []
    for y in PLANES:
        spans = []
        for mesh in meshes:
            lines = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
            if lines is None or not len(lines):
                raise ValueError("Missing jaw section")
            z = lines[:, :, 2]
            spans.append([float(z.min()), float(z.max())])
        overlap = max(0., min(s[1] for s in spans) - max(s[0] for s in spans))
        rows.append(dict(y_m=y, jaw_z_spans_m=spans, overlap_mm=1000*overlap))
    return rows


def compare(candidate, source=None):
    source = fixture() if source is None else source
    result = dict(schema="daedalus.app_gripper_engagement.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), screen_mm=SCREEN_MM,
                  scope="Named jaw section height spans and projected overlap only. "
                        "No contact pressure, grasp stability or APP processing is measured.")
    try:
        a, b = sections(source), sections(candidate)
        rows = []
        for x,y in zip(a,b,strict=True):
            error = abs(x["overlap_mm"]-y["overlap_mm"])
            rows.append(dict(y_m=x["y_m"], source_overlap_mm=x["overlap_mm"],
                             supplied_overlap_mm=y["overlap_mm"], error_mm=error,
                             status="within_screen" if error <= SCREEN_MM else "outside_screen"))
        result.update(status="measured", sections=rows)
    except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def lifted_jaw(source):
    doc, raw = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == "jaw-left"]
    if any(k in node for k in ("matrix", "rotation", "scale")):
        raise ValueError("Unsupported jaw frame")
    translation = np.asarray(node.get("translation", [0, 0, 0]), float)
    translation[2] += .02
    node["translation"] = translation.tolist()
    return encode(doc, raw)


def controls():
    from scripts.app_gripper_aperture import compare as aperture
    source = fixture()
    shifted = lifted_jaw(source)
    return dict(schema="daedalus.app_gripper_engagement_controls.v1",
                identity=compare(source, source), lifted=compare(shifted, source),
                aperture_only=aperture(shifted, source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
