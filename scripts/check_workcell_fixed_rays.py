"""Compare first hits along source-defined orthographic rays in job 400."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_barrel_views import section


def probes(segments,azimuth,inset_um):
    t = np.deg2rad(azimuth)
    c,s = np.cos(t),np.sin(t)
    x = segments[:,:,0]*c+segments[:,:,1]*s
    for ray in (x.min()+inset_um*1e-6,x.max()-inset_um*1e-6):
        hit = (x[:,0]<=ray)!=(x[:,1]<=ray)
        a,b = x[hit].T
        z = -segments[hit,:,0]*s+segments[hit,:,1]*c
        front = (z[:,0]+(ray-a)/(b-a)*(z[:,1]-z[:,0])).max()
        yield np.array([ray*c-front*s,.770,ray*s+front*c])


def first_hit(triangles,owner,point,view):
    # Orthographic camera at positive infinity. Keep the largest signed depth.
    right = np.cross([0,1,0],view)
    up = np.cross(view,right)
    x = triangles@right-point@right
    keep = (x.min(axis=1)<=0)&(x.max(axis=1)>=0)
    tri = triangles[keep]-point
    x = x[keep]
    y = tri@up
    weights = x*np.roll(y,-1,axis=1)-y*np.roll(x,-1,axis=1)
    total = weights.sum(axis=1)
    valid = (abs(total)>1e-18)&((weights*total[:,None]>=0).all(axis=1))
    if not valid.any():
        return None
    bary = np.roll(weights[valid],-1,axis=1)/total[valid,None]
    depth = ((tri[valid]@view)*bary).sum(axis=1)
    i = int(depth.argmax())
    return dict(node=owner[keep][valid][i],depth_um=float(depth[i]*1e6))


def compare(data,decoded=None,*,angles=(180,270,190,280),insets=(25,100,250,500)):
    hashes = json.loads((data/"workcell-web-400-diagonal.json").read_text())["sha256"]
    paths = {"workcell.glb":data/"complex-workcell-001.glb"}
    if decoded is not None:
        paths["decoded.glb"] = decoded
    report = {}
    for key,path in paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[key]:
            raise ValueError("Changed assembly")
        scene = trimesh.load_scene(path,process=False)
        if key=="workcell.glb":
            cuts = section(scene)
        parts = {}
        for node in scene.graph.nodes_geometry:
            matrix,g = scene.graph[node]
            parts[node] = scene.geometry[g].copy().apply_transform(matrix).triangles
        triangles = np.concatenate(list(parts.values()))
        owner = np.repeat(list(parts),[len(v) for v in parts.values()])
        rows = []
        for angle in angles:
            t,e = np.deg2rad([angle,30])
            view = np.array([-np.sin(t)*np.cos(e),np.sin(e),np.cos(t)*np.cos(e)])
            for inset in insets:
                for side,point in zip(("left","right"),probes(cuts["bushing-3-0"],angle,inset),strict=True):
                    rows.append(dict(azimuth=angle,inset_um=inset,side=side,point_m=point.tolist(),
                                 hit=first_hit(triangles,owner,point,view)))
        report[key] = dict(sha256=hashes[key],rows=rows)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decoded",type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"),parser.parse_args().decoded),indent=2,allow_nan=False))
