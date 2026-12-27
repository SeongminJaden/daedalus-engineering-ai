"""Sample packed material fields across changed workcell tessellations."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import study_workcell_packed_material as material

SAMPLES = 32
DISTANCE_M = 50e-6
MIN_NORMAL_DOT = .99
TIE_M = 1e-9
MAX_TRIANGLES = 100_000


def normals(triangles):
    cross = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    lengths = np.linalg.norm(cross, axis=1)
    return cross / np.maximum(lengths[:, None], 1e-30), lengths/2


def probes(triangles, uv, count):
    if type(count) is not int or not 1 <= count <= 64:
        raise ValueError("Expected 1–64 probes per node")
    normal, areas = normals(triangles)
    if not np.isfinite(areas).all() or areas.sum() <= 0:
        raise ValueError("No finite surface area")
    indices = np.searchsorted(np.cumsum(areas), (np.arange(count)+.5)*areas.sum()/count)
    weights = np.array([[.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])[np.arange(count) % 3]
    points = np.einsum("ij,ijk->ik", weights, triangles[indices])
    coords = np.einsum("ij,ijk->ik", weights, uv[indices]) if uv is not None else None
    return points, normal[indices], coords


def project_points(points, triangles):
    """Exact closest point over the bounded triangle set, one probe at a time."""
    if not 0 < len(triangles) <= MAX_TRIANGLES:
        raise ValueError("Candidate triangle count exceeds local review bounds")
    normal, area = normals(triangles)
    keep = np.flatnonzero(area > 1e-20)
    if not len(keep):
        raise ValueError("No nondegenerate target triangles")
    valid = triangles[keep]
    distances, indices, barycentric, ties = [], [], [], []
    for point in points:
        closest = trimesh.triangles.closest_point(valid, np.broadcast_to(point, (len(valid), 3)))
        distance = np.linalg.norm(closest-point, axis=1)
        best = int(np.argmin(distance))
        bary = trimesh.triangles.points_to_barycentric(valid[best:best+1], closest[best:best+1])[0]
        if not np.isfinite(bary).all():
            raise ValueError("Invalid closest-point barycentric coordinates")
        distances.append(distance[best])
        indices.append(keep[best])
        barycentric.append(bary)
        ties.append(keep[distance <= distance[best]+TIE_M])
    return np.asarray(distances), np.asarray(indices), np.asarray(barycentric), ties, normal


def interpolate(uv, indices, bary):
    return np.einsum("ij,ijk->ik", bary, uv[indices]) if uv is not None else np.zeros((len(indices), 2))


def direction(source, candidate, count, compare_material):
    pa, ua, ma, oa, fa = source
    pb, ub, mb, ob, fb = candidate
    points, sn, suv = probes(pa, ua, count)
    distance, indices, bary, ties, cn = project_points(points, pb)
    dot = np.einsum("ij,ij->i", sn, cn[indices])
    matched = (distance <= DISTANCE_M) & (dot >= MIN_NORMAL_DOT)
    result = dict(probes=count, within_distance=int((distance <= DISTANCE_M).sum()),
                  oriented_matches=int(matched.sum()), max_distance_m=float(distance.max()),
                  mean_distance_m=float(distance.mean()))
    if compare_material:
        expected = material.sample(suv, ma, oa, fa) if suv is not None else None
        if expected is None:
            raise ValueError("Source material needs UV coordinates")
        actual = material.sample(interpolate(ub, indices, bary), mb, ob, fb)
        ambiguous = np.zeros(count, dtype=bool)
        if ub is not None:
            for i, tied in enumerate(ties):
                if len(tied) < 2:
                    continue
                # Evaluate UV at the closest point on each tied triangle.
                cp = trimesh.triangles.closest_point(pb[tied], np.broadcast_to(points[i], (len(tied), 3)))
                bc = trimesh.triangles.points_to_barycentric(pb[tied], cp)
                if not np.isfinite(bc).all():
                    ambiguous[i] = True
                    continue
                tuv = interpolate(ub, tied, bc)
                values = material.sample(tuv, mb, ob, fb)
                ambiguous[i] = np.any(np.abs(values-actual[i]) > 1/255+1e-12)
        scored = matched & ~ambiguous
        delta = np.abs(expected-actual)
        result.update(ambiguous=int(ambiguous.sum()), scored=int(scored.sum()),
                      mean_absolute_error=delta[scored].mean(axis=0).tolist() if scored.any() else None,
                      max_absolute_error=delta[scored].max(axis=0).tolist() if scored.any() else None)
    return result


def review(source, candidate, count=SAMPLES):
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    nodes = {}
    for name in material.texture.bank.NAMES[:12]:
        x, y = material.binding(a, ab, name), material.binding(b, bb, name)
        nodes[name] = dict(source_to_candidate=direction(x, y, count, True),
                           candidate_to_source=direction(y, x, count, False))
    return dict(schema="daedalus.workcell_material_surface.v1", source_sha256=material.digest(source),
                candidate_sha256=material.digest(candidate), probes_per_node=count,
                distance_limit_m=DISTANCE_M, minimum_normal_dot=MIN_NORMAL_DOT,
                channels=["roughness", "metalness", "occlusion"], nodes=nodes,
                scope="Area-stratified deterministic surface probes in both directions. Material scores "
                      "use only oriented, unambiguous source-to-candidate matches. "
                      "This is a sparse local screen, not full geometry or rendered quality verification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--probes", type=int, default=SAMPLES)
    args = p.parse_args()
    source, _ = material.build()
    print(json.dumps(review(source, args.candidate.read_bytes(), args.probes), indent=2, allow_nan=False))
