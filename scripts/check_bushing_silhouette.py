"""Measure two orthographic scanlines of a reduced bushing after GLB export."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_selective_rings import selective_mesh


def edges(mesh,height,angles):
    segments = trimesh.intersections.mesh_plane(mesh,[0,1,0],[0,height,0])
    points = (segments.reshape(-1,3)[:,[0,2]]-[.8,-.55])*1e6
    radians = np.deg2rad(angles)
    projected = np.column_stack((np.cos(radians),np.sin(radians)))@points.T
    return np.column_stack((projected.min(axis=1),projected.max(axis=1)))


def compare(data):
    path = data/"isolated-bushing-415-source.glb"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=json.loads((data/"bushing-web-415-step-fit.json").read_text())["source_sha256"]:
        raise ValueError("Changed reference")
    source = trimesh.load_scene(path,process=False).to_mesh()
    angles = np.arange(256)*180/256
    rows = []
    for barrel in (False,True):
        mesh = selective_mesh(source,list(range(0,128,2)),retain_flange=True,retain_barrel=barrel)
        blob = mesh.export(file_type="glb")
        loaded = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
        if not loaded.is_volume or loaded.euler_number!=0:
            raise ValueError("Invalid GLB topology")
        for height in (.749,.770):
            error = edges(loaded,height,angles)-edges(source,height,angles)
            loss = error[:,0]-error[:,1]
            rows.append(dict(faces=len(loaded.faces),glb_bytes=len(blob),height_m=height,
                             peak_edge_um=float(abs(error).max()),peak_width_loss_um=float(loss.max()),
                             peak_center_um=float(abs(error.mean(axis=1)).max()),
                             width_loss_ge_one_pixel={str(p):int((loss>=p).sum()) for p in (10,25,50)}))
    return dict(source_sha256=digest,views=len(angles),angle_step_deg=float(angles[1]),rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
