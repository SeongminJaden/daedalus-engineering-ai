"""Separate projected barrel misses from background hits in archived WEB jobs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_fixed_rays import first_hit


def margin(triangles,point,azimuth,side):
    t,e = np.deg2rad([azimuth,30])
    right = np.array([np.cos(t),0,np.sin(t)])
    view = np.array([-np.sin(t)*np.cos(e),np.sin(e),np.cos(t)*np.cos(e)])
    relative = triangles-point
    # Intersect triangle edges with the plane of the probe's image row.
    y = relative@np.cross(view,right)
    i,j = np.where((y<=0)!=(np.roll(y,-1,axis=1)<=0))
    k = (j+1)%3
    f = y[i,j]/(y[i,j]-y[i,k])
    crossings = relative[i,j]+f[:,None]*(relative[i,k]-relative[i,j])
    outward = (crossings@right)*(-1 if side=="left" else 1)
    index = int(outward.argmax())
    hit = first_hit(triangles,np.zeros(len(triangles)),point,view)
    return dict(margin_um=float(outward[index]*1e6),contour_y_mm=float((crossings[index,1]+point[1])*1000),
                depth_um=None if hit is None else hit["depth_um"])


def meshes(data,archive=None):
    plan = json.loads((data/"bushing-web-415-context.json").read_text())
    files = {"source":data/"isolated-bushing-415-source.glb"}
    if archive is not None:
        files.update(workcell=archive/"complex-workcell-001/decoded.glb",
                     isolated=archive/"bushing-control-001/bushing-3-0_glb.low.glb")
    for label,path in files.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=plan[label]["sha256"]:
            raise ValueError("Changed control")
        scene = trimesh.load_scene(path,process=False)
        if label=="workcell":
            matrix,key = scene.graph["bushing-3-0"]
            mesh = scene.geometry[key].copy().apply_transform(matrix)
        else:
            mesh = scene.to_mesh()
        yield label,mesh


def compare(data,archive=None):
    raw = (data/"workcell-web-400-fixed-rays.json").read_bytes()
    rays = json.loads(raw)["workcell.glb"]["rows"]
    rows = []
    for label,mesh in meshes(data,archive):
        for ray in rays:
            if ray["inset_um"]==25:
                a,side = ray["azimuth"],ray["side"]
                rows.append(dict(model=label,azimuth=a,side=side,
                    **margin(mesh.triangles,np.array(ray["point_m"]),a,side)))
    return dict(ray_sha256=hashlib.sha256(raw).hexdigest(),rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"),parser.parse_args().archive),indent=2,allow_nan=False))
