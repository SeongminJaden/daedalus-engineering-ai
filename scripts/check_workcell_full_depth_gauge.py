"""Measure continuous axial gauge clearance against bushing surface triangles."""
import hashlib
import json

import numpy as np

from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_camera_pair import source_bytes
from scripts.screen_complex_bushing_quantization import quantize
from scripts.select_clearance_mesh import cross

SOURCE = "complex-workcell-002.glb"
RADIUS_M = .00998


def closest_surface(triangles, center_xz):
    """Return the nearest projected surface point and its world-space witness."""
    tri = np.asarray(triangles, dtype=float)
    center = np.asarray(center_xz, dtype=float)
    if (tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri) or center.shape != (2,)
            or not np.isfinite(tri).all() or not np.isfinite(center).all()):
        raise ValueError("Invalid triangles or axis")
    p = tri[:, :, [0, 2]]-center
    edges = np.roll(p, -1, axis=1)-p
    sides = cross(edges, -p)
    area = cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0])
    inside = ((sides >= 0).all(axis=1) | (sides <= 0).all(axis=1)) & (np.abs(area) > 1e-24)
    if inside.any():
        i = int(np.flatnonzero(inside)[0])
        a, b, c = p[i]
        u = cross(-a, c-a)/area[i]
        v = cross(b-a, -a)/area[i]
        weights = np.array([1-u-v, u, v])
        return 0., i, (weights @ tri[i]).tolist()
    length2 = (edges*edges).sum(axis=2)
    fraction = np.divide(-(p*edges).sum(axis=2), length2, out=np.zeros_like(length2), where=length2 > 0)
    fraction = np.clip(fraction, 0, 1)
    distance2 = ((p+fraction[:, :, None]*edges)**2).sum(axis=2)
    i, edge = np.unravel_index(int(np.argmin(distance2)), distance2.shape)
    t = fraction[i, edge]
    point = (1-t)*tri[i, edge]+t*tri[i, (edge+1)%3]
    return float(np.sqrt(distance2[i, edge])), int(i), point.tolist()


def audit(candidate=None):
    raw = source_bytes(SOURCE)
    if candidate is None:
        candidates = {"source": raw, **{str(bits): quantize(raw, bits)[0] for bits in (12, 14)}}
    else:
        from scripts.prepare_animated_slide import parse
        from scripts.audit_workcell_motion_return_quality import check_static_bushings
        doc, _ = parse(candidate)
        if doc.get("animations"):
            raise ValueError("Provide a static GLB for full-depth gauge review")
        check_static_bushings(candidate)
        candidates = {"source": raw, "returned": candidate}
    scenes = {name: load(blob) for name, blob in candidates.items()}
    names = sorted(n for n in scenes["source"].graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected source bushing roster")
    rows = []
    for name in names:
        ref = mesh_at(scenes["source"], name)
        center = ref.bounds.mean(axis=0)[[0, 2]]
        row = dict(node=name, axis_xz_m=center.tolist(), candidates={})
        for label, scene in scenes.items():
            mesh = mesh_at(scene, name)
            if mesh is None:
                row["candidates"][label] = None
                continue
            radius, face, point = closest_surface(mesh.triangles, center)
            row["candidates"][label] = dict(clearance_um=(radius-RADIUS_M)*1e6,
                                           face_index=face, witness_m=point)
        rows.append(row)
    summary = {}
    for label in candidates:
        known = [r for r in rows if r["candidates"][label] is not None]
        summary[label] = dict(unresolved=len(rows)-len(known),
            nonpositive=sum(r["candidates"][label]["clearance_um"] <= 0 for r in known),
            sign_changes=sum((r["candidates"]["source"]["clearance_um"] > 0) !=
                             (r["candidates"][label]["clearance_um"] > 0) for r in known),
            minimum_um=min((r["candidates"][label]["clearance_um"] for r in known), default=None))
    return dict(schema="daedalus.workcell_full_depth_gauge.v1", radius_m=RADIUS_M,
                hashes={k: hashlib.sha256(v).hexdigest() for k, v in candidates.items()},
                summary=summary, rows=rows, scope="Fixed source axis, zero tilt, full bushing surface. "
                "Projection gives the minimum radial distance to any triangle. "
                "Surface intrusion is not a contact mechanics or assembly-path result.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local static GLB")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
