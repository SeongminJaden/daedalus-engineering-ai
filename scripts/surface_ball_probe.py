"""Height of a vertically descending rigid ball at first contact with a height field."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.evaluate_app_surface import sample_residuals

DOCS = Path(__file__).resolve().parents[1]/"docs/physical_ai"


def first_touch(triangles, xy, radius):
    """Maximum supported center height in metres, including edge and vertex contacts."""
    if not np.isfinite(radius) or radius <= 0 or not len(triangles):
        raise ValueError("Expected positive radius and local triangles")
    p = triangles.copy().astype(float)
    p[:, :, :2] -= xy
    u, v = p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]
    normal = np.cross(u, v)
    if np.any(normal[:, 2] == 0):
        raise ValueError("Vertical or degenerate projected triangle")
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    normal *= np.sign(normal[:, 2:3])
    z = ((normal*p[:, 0]).sum(axis=1)+radius)/normal[:, 2]
    point = -radius*normal
    point[:, 2] += z
    inside = (trimesh.triangles.points_to_barycentric(p, point) >= -1e-12).all(axis=1)
    # Along an edge, maximize z(t) + sqrt(r^2 - d_xy(t)^2) on the clipped segment.
    a = p.reshape(-1, 3)
    d = (np.roll(p, -1, axis=1)-p).reshape(-1, 3)
    length = np.linalg.norm(d[:, :2], axis=1)
    along = -(a[:, :2]*d[:, :2]).sum(axis=1)/length
    perp = a[:, :2] + (along/length)[:, None]*d[:, :2]
    span = np.sqrt(np.maximum(0, radius**2-(perp**2).sum(axis=1)))
    t = np.clip((along+span*d[:, 2]/np.linalg.norm(d, axis=1))/length, 0, 1)
    edge = a+t[:, None]*d
    remaining = radius**2-(edge[:, :2]**2).sum(axis=1)
    valid = remaining >= 0
    heights = np.r_[z[inside], edge[valid, 2]+np.sqrt(remaining[valid])]
    if not heights.size:
        raise ValueError("Probe missed the mesh")
    return float(heights.max())


def probe(blob, digest, radius=.005):
    if sha256(blob).hexdigest() != digest:
        raise ValueError("Surface digest mismatch")
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
    tri = mesh.triangles
    lo, hi = tri[:, :, :2].min(axis=1), tri[:, :, :2].max(axis=1)
    heights = []
    for x in (np.arange(17)+.37)/17:
        keep = (lo[:, 0] <= x+radius) & (hi[:, 0] >= x-radius)
        strip = tri[keep]
        low, high = lo[keep, 1], hi[keep, 1]
        for y in (np.arange(17)+.61)/17:
            local = strip[(low <= y+radius) & (high >= y-radius)]
            heights.append(first_touch(local, [x, y], radius)-radius)
    return np.asarray(heights)


def study(root, radius_mm=5):
    reference = json.loads((DOCS/"surface-web-388.json").read_text())
    cases = json.loads((DOCS/"app-stress-inputs-001.json").read_text())["cases"]
    files = {"source": ("surface-web-001/surface-128-512.glb", reference["source"]["sha256"]),
             "returned": ("surface-web-001/surface-128-512_glb.low.glb", reference["returned"]["sha256"])}
    for row in cases:
        if row["pixels"] == 512 and row["cells"] != 128:
            files[f'offline_{row["cells"]}'] = ("app_workcell_stress/"+row["file"], row["sha256"])
    heights = {key:probe((root/path).read_bytes(), digest, radius_mm/1000) for key,(path,digest) in files.items()}
    rows = {}
    for key, values in heights.items():
        delta = (values-heights["source"])*1e6
        rows[key] = dict(sha256=files[key][1], contact_tip_mm=(values*1000).round(8).tolist(),
                         rms_vs_source_um=float(np.sqrt(np.mean(delta**2))),
                         min_vs_source_um=float(delta.min()), max_vs_source_um=float(delta.max()))
    point = {}
    for key in ("source", "returned"):
        residuals, missing, ambiguous = sample_residuals((root/files[key][0]).read_bytes())
        if missing or ambiguous:
            raise ValueError("Incomplete point reference")
        point[key] = residuals*1000
    point_change = point["returned"]-point["source"]
    ball_change = (heights["returned"]-heights["source"])*1e6
    reversals = [dict(index=int(i), point_um=float(point_change[i]), ball_um=float(ball_change[i]))
                 for i in np.flatnonzero(point_change*ball_change < 0)]
    return dict(sign_reversals=reversals, max_change_difference_um=float(abs(ball_change-point_change).max()),
                schema="daedalus.ball_probe.v1", radius_mm=radius_mm, grid=[17,17], offset=[.37,.61],
                order="x outer, y inner", cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(study(parser.parse_args().root), indent=2, sort_keys=True, allow_nan=False))
