"""Diagnose shared scene scale and local anchor drift in a label-roll GLB."""
import argparse
import io
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.review_workcell_label_roll import NAMES, mesh_at

REL_TOL = .01


def anchors(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    points = {}
    for name in NAMES:
        mesh = mesh_at(scene, name)
        if mesh is None or not np.isfinite(mesh.area) or mesh.area <= 0:
            raise ValueError("Missing or degenerate anchor: " + name)
        point = np.asarray(mesh.centroid)
        if not np.isfinite(point).all():
            raise ValueError("Invalid anchor: " + name)
        points[name] = point
    return points


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    result = dict(schema="daedalus.label_roll_scale_review.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), relative_tolerance=REL_TOL,
                  service_provenance_verified=False,
                  scope="Rest-pose surface centroids of named parts. Pair distances are invariant to "
                        "rigid motion. This diagnostic does not establish units, animation or clearance.")
    try:
        a, b = anchors(source), anchors(candidate)
        rows = []
        for x, y in combinations(NAMES, 2):
            ref, got = float(np.linalg.norm(a[x]-a[y])), float(np.linalg.norm(b[x]-b[y]))
            if ref < 1e-6:
                raise ValueError("Reference anchors too close")
            rows.append(dict(pair=[x, y], source_m=ref, candidate_m=got, ratio=got/ref))
        scale = float(np.median([r["ratio"] for r in rows]))
        if scale <= 0:
            return dict(result, status="unresolved", reason="collapsed_anchors", pairs=rows)
        residual = max(abs(r["ratio"]/scale-1) for r in rows)
        status = ("local_or_nonuniform_change" if residual > REL_TOL else
                  "shared_scale_change" if abs(scale-1) > REL_TOL else "consistent_distances")
        return dict(result, status=status, median_scale=scale, max_relative_residual=residual,
                    pairs=rows, centroid_shift_m={n: float(np.linalg.norm(b[n]-a[n])) for n in NAMES})
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc))


def control(kind):
    doc, binary = parse(build())
    scene = doc["scenes"][doc.get("scene", 0)]
    if kind in ("scale", "translation"):
        root = len(doc["nodes"])
        transform = dict(scale=[2., 2., 2.]) if kind == "scale" else dict(translation=[.1, 0., 0.])
        doc["nodes"].append(dict(name="synthetic-transform-control", children=scene["nodes"], **transform))
        scene["nodes"] = [root]
    elif kind == "jaw":
        node, = [n for n in doc["nodes"] if n.get("name") == "label-roll-jaw-right"]
        pos = node.get("translation", [0., 0., 0.])
        node["translation"] = [pos[0]+.01, pos[1], pos[2]]
    else:
        raise ValueError("Unknown synthetic control")
    return encode(doc, binary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    out = (dict(synthetic=True, identity=compare(build()), scale=compare(control("scale")),
                translation=compare(control("translation")), jaw=compare(control("jaw")))
           if args.controls else compare(args.candidate.read_bytes()))
    print(json.dumps(out, indent=2, allow_nan=False))
