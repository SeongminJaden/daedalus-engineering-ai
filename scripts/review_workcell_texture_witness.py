"""Project texture-guided material witnesses onto a returned workcell surface."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import review_workcell_material_surface as surface
from scripts import study_workcell_material_patch_coverage as coverage
from scripts import study_workcell_packed_material as material


def witness(source, candidate):
    pa, ua, ma, oa, fa = source
    pb, ub, mb, ob, fb = candidate
    if ua is None or ub is None:
        return dict(status="unresolved", reason="UV coordinates required")
    try:
        search = coverage.texture_witness(source, candidate)
    except ValueError as exc:
        return dict(status="unresolved", reason=str(exc))
    xy = search["texel_xy"]
    if xy is None:
        return dict(status="no_mapped_witness", changed_texels=search["changed_texels"])
    h, w = ma.shape[:2]
    center = np.array([(xy[0]+.5)/w, (xy[1]+.5)/h])
    location = coverage.pixel_location(ua, center)
    if location is None:
        raise ValueError("Lost source witness")
    index, weights = location
    point = weights @ pa[index]
    source_uv = (weights @ ua[index])[None, :]
    normal, area = surface.normals(pa[index:index+1])
    if area[0] <= 1e-20:
        return dict(status="unresolved", reason="Degenerate source triangle")
    distance, indices, bary, ties, cn = surface.project_points(point[None, :], pb)
    dot = float(normal[0] @ cn[indices[0]])
    result = dict(changed_texels=search["changed_texels"], source_texel_xy=xy,
                  distance_m=float(distance[0]), normal_dot=dot)
    if distance[0] > surface.DISTANCE_M or dot < surface.MIN_NORMAL_DOT:
        return dict(result, status="unmatched")
    if not len(ties[0]):
        return dict(result, status="unresolved", reason="No candidate triangle")
    uv = surface.interpolate(ub, indices, bary)
    actual = material.sample(uv, mb, ob, fb)[0]
    if len(ties[0]) > 1:
        tied = ties[0]
        closest = trimesh.triangles.closest_point(pb[tied], np.broadcast_to(point, (len(tied), 3)))
        weights = trimesh.triangles.points_to_barycentric(pb[tied], closest)
        if not np.isfinite(weights).all():
            return dict(result, status="ambiguous")
        values = material.sample(surface.interpolate(ub, tied, weights), mb, ob, fb)
        if np.any(np.abs(values-actual) > 1/255+1e-12):
            return dict(result, status="ambiguous")
    expected = material.sample(source_uv, ma, oa, fa)[0]
    delta = np.abs(expected-actual)
    return dict(result, status="measured", absolute_error=delta.tolist(),
                changed_channels=(delta > 1/255+1e-12).tolist())


def review(source, candidate):
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    nodes = {name: witness(material.binding(a, ab, name), material.binding(b, bb, name))
             for name in material.texture.bank.NAMES[:12]}
    return dict(schema="daedalus.workcell_texture_witness.v1", source_sha256=material.digest(source),
                candidate_sha256=material.digest(candidate), nodes=nodes,
                scope="One source texture-guided witness per node, projected onto candidate triangles. "
                      "Matching packed image dimensions required. UV-only changes and unmapped "
                      "texture changes may be missed. Combine with geometric and sparse surface checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    source, _ = material.build()
    print(json.dumps(review(source, args.candidate.read_bytes()), indent=2, allow_nan=False))
