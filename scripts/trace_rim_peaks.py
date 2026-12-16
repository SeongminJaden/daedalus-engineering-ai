"""Recover bushing faces at the five large overhead depth changes in job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def intersections(mesh, xz):
    """Solve projected barycentric coordinates in each nonvertical face."""
    triangles = mesh.triangles
    xz_tri = triangles[:,:,[0,2]]
    matrix = (xz_tri[:,1:] - xz_tri[:,:1]).transpose(0,2,1)
    ids = np.flatnonzero(abs(np.linalg.det(matrix)) > 1e-18)
    uv = np.linalg.solve(matrix[ids], (xz-xz_tri[ids,0])[:,:,None])[:,:,0]
    weights = np.column_stack([1-uv.sum(axis=1), uv])
    hits = []
    for i in np.flatnonzero(weights.min(axis=1) >= -1e-10):
        face = int(ids[i])
        y = weights[i] @ triangles[face,:,1]
        hits.append(dict(face=face, y_mm=float(y*1000), normal_y=float(mesh.face_normals[face,1])))
    return sorted(hits, key=lambda hit: -hit["y_mm"])


def study(root, data):
    raw = (data/"workcell-web-400-rim-depth.json").read_bytes()
    depth = json.loads(raw)
    manifest = (data/"workcell-web-400-diagonal.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != depth["inputs"]["diagonal"]:
        raise ValueError("Changed manifest")
    meshes = {}
    for name, digest in json.loads(manifest)["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path, process=False).dump()
        meshes[name], = [m for m in scene if m.metadata["name"] == depth["target"]]
    rows = []
    for row in depth["rows"]:
        if row["maximum_rise_um"] <= 25000:
            continue
        xz = np.array(depth["vertex_m"])[[0,2]] + np.array(row["at_xz_um"])*1e-6
        hits = {name:intersections(m, xz) for name,m in meshes.items()}
        rise = hits["decoded.glb"][0]["y_mm"] - hits["workcell.glb"][0]["y_mm"]
        if abs(rise*1000-row["maximum_rise_um"]) > 1e-5:
            raise ValueError("First hits disagree with full-scene depth")
        rows.append(dict(phase_um=row["phase_um"], xz_m=xz.tolist(), hits=hits))
    return dict(depth_sha256=hashlib.sha256(raw).hexdigest(), target=depth["target"], rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
