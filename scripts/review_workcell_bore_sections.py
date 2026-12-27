"""Compare centered rigid-pin clearance on sampled bushing bore sections."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import check_complex_workcell_bore_resolution as bore
from scripts import study_workcell_packed_material as material

DEPTHS = (-.2, 0., .2)
PIN_RADIUS_M = .00998


def sections(triangles, center, height):
    triangles = np.asarray(triangles, float)
    if (triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not len(triangles)
            or len(triangles) > 100_000 or not np.isfinite(triangles).all()
            or not np.isfinite(height) or height <= 0 or not np.isfinite(center).all()):
        raise ValueError("Expected bounded finite bore geometry")
    vertices = triangles.reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices=vertices, faces=np.arange(len(vertices)).reshape(-1, 3), process=False)
    rows = []
    for depth in DEPTHS:
        origin = np.array(center, float)
        origin[1] += depth*height
        try:
            segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], origin)
            radius = bore.bore_radius(segments, np.asarray(center)[[0, 2]])
            rows.append(dict(depth_fraction=depth, status="measured", radius_mm=radius*1000,
                             clearance_um=(radius-PIN_RADIUS_M)*1e6))
        except (ValueError, IndexError, TypeError) as exc:
            rows.append(dict(depth_fraction=depth, status="unresolved", reason=str(exc)))
    return rows


def compare(source, candidate):
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    nodes = {}
    for name in material.texture.bank.NAMES[:12]:
        x, y = material.binding(a, ab, name)[0], material.binding(b, bb, name)[0]
        v = x.reshape(-1, 3).astype(float)
        center = (v.min(axis=0)+v.max(axis=0))/2
        height = np.ptp(v[:, 1])
        before, after = sections(x, center, height), sections(y, center, height)
        rows = []
        for ref, out in zip(before, after, strict=True):
            delta = out["clearance_um"]-ref["clearance_um"] if ref["status"] == out["status"] == "measured" else None
            rows.append(dict(source=ref, candidate=out, difference_um=delta))
        nodes[name] = rows
    return dict(schema="daedalus.workcell_bore_sections.v1", source_sha256=material.digest(source),
                candidate_sha256=material.digest(candidate), pin_diameter_mm=2*PIN_RADIUS_M*1000,
                nodes=nodes, scope="Three source-anchored sections of identity-root bushings. "
                "Centered rigid pin and straight Y axis only. Negative clearance indicates radial "
                "interference in the sampled section. No full-depth, tilt or compliance guarantee.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    source, _ = material.build()
    print(json.dumps(compare(source, args.candidate.read_bytes()), indent=2, allow_nan=False))
