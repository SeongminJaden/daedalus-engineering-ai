"""Simulate rigid two-stop location at fixed yaw before a vertical pin stroke."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_selective_rings import selective_mesh
from scripts.select_clearance_mesh import minimum_radius


def locate(source,part,axis,radius,angles):
    radians = np.deg2rad(angles)
    u = np.column_stack((np.cos(radians),np.sin(radians)))
    normals = np.stack((u,np.column_stack((-u[:,1],u[:,0]))),axis=1)
    def distances(mesh):
        points = (mesh.vertices[:,[0,2]]-axis)*1e6
        return (normals@points.T).max(axis=2)
    # Both stops are tangent to the reference flange. Their normals form
    # an orthonormal basis, so each support deficit fixes one component.
    delta = distances(source)-distances(part)
    shift = (normals*delta[:,:,None]).sum(axis=1)
    triangles = (part.triangles[:,:,[0,2]]-axis)*1e6
    gaps = np.array([minimum_radius(triangles+d)-radius for d in shift])
    worst = int(gaps.argmin())
    return dict(faces=len(part.faces),interferences=int((gaps<0).sum()),
                max_shift_um=float(np.linalg.norm(shift,axis=1).max()),
                worst_deg=angles[worst],worst_shift_xz_um=shift[worst].tolist(),
                clearance_um=gaps.tolist())


def compare(data):
    raw = (data/"bushing-web-415-radius-tradeoff.json").read_bytes()
    plan = json.loads(raw)
    fit = (data/"bushing-web-415-step-fit.json").read_bytes()
    path = data/"isolated-bushing-415-source.glb"
    if hashlib.sha256(fit).hexdigest()!=plan["fit_sha256"] or hashlib.sha256(path.read_bytes()).hexdigest()!=json.loads(fit)["source_sha256"]:
        raise ValueError("Changed profile reference")
    source = trimesh.load_scene(path,process=False).to_mesh()
    axis = np.array([.8,-.55])
    angles = [i*360/256 for i in range(256)]
    rows = []
    for count,flange in ((64,False),(93,False),(112,False),(64,True)):
        indices = list(range(0,128,2))
        if count!=64:
            choice, = [r for r in plan["rows"] if r["meridians"]==count]
            indices = sorted(set(range(128))-set(choice["omitted"]))
        part = selective_mesh(source,indices,retain_flange=flange)
        rows.append(dict(exterior_count=count,retain_flange=flange,
                         **locate(source,part,axis,plan["radius_um"],angles)))
    return dict(tradeoff_sha256=hashlib.sha256(raw).hexdigest(),axis_xz_m=axis.tolist(),
                radius_um=plan["radius_um"],angles_deg=angles,rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
