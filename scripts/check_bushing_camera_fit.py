"""Propagate two orthographic silhouette midpoint errors into pin clearance."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_selective_rings import selective_mesh
from scripts.check_bushing_silhouette import edges
from scripts.select_clearance_mesh import minimum_radius


def load_control(data):
    raw = (data/"bushing-web-415-staggered.json").read_bytes()
    plan = json.loads(raw)
    path = data/"isolated-bushing-415-source.glb"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=plan["source_sha256"]:
        raise ValueError("Changed source")
    source = trimesh.load_scene(path,process=False).to_mesh()
    indices = list(range(0,65,2))+list(range(65,128,2))
    mesh = selective_mesh(source,indices,retain_flange=True,retain_barrel=True,retain_flange_chamfers=True)
    blob = mesh.export(file_type="glb")
    part = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
    if not part.is_volume or len(part.faces)!=2820:
        raise ValueError("Changed topology")
    return raw,plan,source,part,blob


def compare(data):
    raw,plan,source,part,blob = load_control(data)
    triangles = (part.triangles[:,:,[0,2]]-[.8,-.55])*1e6
    radius = 9980
    angles = np.arange(256)*180/256
    t = np.deg2rad(angles[:128])
    u = np.column_stack((np.cos(t),np.sin(t)))
    v = np.column_stack((-np.sin(t),np.cos(t)))
    rows = []
    for name in ("shoulder_bevel","top_bevel","barrel"):
        height = plan["rows"][0]["bands"][name]["height_m"]
        bias = (edges(part,height,angles)-edges(source,height,angles)).mean(axis=1)
        shift = u*bias[:128,None]+v*bias[128:,None]
        gaps = np.array([minimum_radius(triangles-d)-radius for d in shift])
        i = int(gaps.argmin())
        rows.append(dict(band=name,height_m=height,worst_deg=float(angles[i]),
                         shift_xz_um=shift[i].tolist(),max_offset_um=float(np.linalg.norm(shift,axis=1).max()),
                         min_gap_um=float(gaps[i]),interferences=int((gaps<0).sum()),
                         below_5_um=int((gaps<5).sum())))
    return dict(plan_sha256=hashlib.sha256(raw).hexdigest(),glb_sha256=hashlib.sha256(blob).hexdigest(),
                pin_radius_um=radius,view_pairs=len(t),rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
