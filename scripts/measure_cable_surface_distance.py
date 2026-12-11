"""Resolve the least adjacent jacket distance in the separated WEB 400 cable meshes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.bound_workcell_cable_distance import bounds


def closest_features(a, b):
    """Return closest points on two separated triangles and a supporting-plane lower bound."""
    # Boundary minima include vertex/edge pairs, interior edge/edge pairs,
    # or a projected vertex inside the opposite face.
    candidates = []
    for p, q, reverse in ((a, b, False), (b, a, True)):
        basis = (q[1:] - q[0]).T
        uv = np.linalg.lstsq(basis, (p - q[0]).T, rcond=None)[0].T
        for vertex, coords in zip(p, uv):
            if min(coords) >= 0 and sum(coords) <= 1:
                face_point = q[0] + basis @ coords
                pair = (face_point, vertex) if reverse else (vertex, face_point)
                candidates.append(("vertex-face", *pair))
        for start, end in zip(q, np.roll(q, -1, axis=0)):
            d = end - start
            t = ((p - start) @ d / (d @ d)).clip(0, 1) if d @ d else np.zeros(3)
            for vertex, closest in zip(p, start + t[:, None] * d):
                pair = (closest, vertex) if reverse else (vertex, closest)
                candidates.append(("vertex-edge", *pair))
    for pa, qa in zip(a, np.roll(a, -1, axis=0)):
        for pb, qb in zip(b, np.roll(b, -1, axis=0)):
            u, v = qa - pa, qb - pb
            st, _, rank, _ = np.linalg.lstsq(np.column_stack((u, -v)), pb - pa, rcond=None)
            if rank == 2 and np.all((st >= 0.) & (st <= 1.)):
                candidates.append(("edge-edge", pa + st[0] * u, pb + st[1] * v))
    kind, p, q = min(candidates, key=lambda r: np.linalg.norm(r[1] - r[2]))
    delta = q - p
    distance = np.linalg.norm(delta)
    if distance == 0:
        raise ValueError("Expected separated cable surfaces")
    axis = delta / distance
    # The separation of all vertex projections bounds every point on both
    # convex triangles. This independently checks each feature minimization.
    lower = max(0., np.min((b - p) @ axis) - np.max((a - p) @ axis))
    if distance - lower > 1e-10:
        raise ValueError("Triangle witness and projection bound do not agree")
    return float(distance), float(lower), kind, p, q


def inspect(path):
    scene = trimesh.load_scene(path, process=False)
    jackets = [m for m in scene.dump() if m.metadata["name"].startswith("cable-")]
    meshes = {m.metadata["name"]: m for m in jackets}
    names = [f"cable-{i}" for i in range(8)]
    if len(jackets) != 8 or set(meshes) != set(names):
        raise ValueError("Expected eight named jacket meshes")
    pairs = [dict(names=[i,j], **bounds(meshes[i].vertices, meshes[j].vertices))
             for i,j in zip(names, names[1:])]
    initial_mm = min(pair["upper_mm"] for pair in pairs)
    best = None
    lower_bounds = []
    for pair in pairs:
        if pair["lower_mm"] > initial_mm + 1e-7:
            lower_bounds.append(pair["lower_mm"])
            continue
        a, b = (meshes[n].triangles for n in pair["names"])
        blo, bhi = b.min(axis=1), b.max(axis=1)
        pair["triangle_pairs"] = len(a) * len(b)
        pair["evaluated"] = 0
        threshold = initial_mm / 1000 + 1e-10
        for i, face in enumerate(a):
            gaps = np.maximum(0, np.maximum(blo - face.max(axis=0), face.min(axis=0) - bhi))
            candidates = np.flatnonzero(np.einsum("ij,ij->i", gaps, gaps) <= threshold**2)
            pair["evaluated"] += len(candidates)
            for j in candidates:
                distance, lower, feature, p, q = closest_features(face, b[j])
                lower_bounds.append(1000 * lower)
                if best is None or distance * 1000 < best["distance_mm"]:
                    best = dict(distance_mm=distance * 1000, names=pair["names"],
                                face_indices=[i, int(j)], feature=feature,
                                witness_xyz_m=[p.tolist(), q.tolist()])
        lower_bounds.append(threshold * 1000)
    if best is None:
        raise ValueError("No face pair inside initial distance bound")
    nonadjacent = min(max(0., meshes[a].bounds[0, 2] - meshes[b].bounds[1, 2],
                          meshes[b].bounds[0, 2] - meshes[a].bounds[1, 2])
                      for i, a in enumerate(names) for b in names[i + 2:]) * 1000
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), adjacent_pairs=pairs,
                minimum_nonadjacent_z_bound_mm=float(nonadjacent),
                initial_upper_mm=initial_mm, certified_lower_mm=min(lower_bounds), witness=best)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(inspect(parser.parse_args().export), indent=2, allow_nan=False))
