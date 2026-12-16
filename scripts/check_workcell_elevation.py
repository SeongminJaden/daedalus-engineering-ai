"""Test elevated rays from two near-edge points on an installed barrel."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_barrel_views import section


def clear_angles(triangles,segments,deg,elevations):
    t = np.deg2rad(deg)
    c,s = np.cos(t),np.sin(t)
    x = segments[:,:,0]*c+segments[:,:,1]*s
    horizontal = triangles[:,:,0]*c+triangles[:,:,2]*s
    low,high = horizontal.min(axis=1),horizontal.max(axis=1)
    clear = np.ones(len(elevations),dtype=bool)
    for ray in (x.min()+25e-6,x.max()-25e-6):
        hit = (x[:,0]<=ray)!=(x[:,1]<=ray)
        a,b = x[hit].T
        z = -segments[hit,:,0]*s+segments[hit,:,1]*c
        front = (z[:,0]+(ray-a)/(b-a)*(z[:,1]-z[:,0])).max()
        # Slice each triangle along the vertical plane through this probe.
        keep = (low<=ray)&(ray<high)
        h = horizontal[keep]
        tri = triangles[keep]
        yz = np.stack((tri[:,:,1]-.770,-tri[:,:,0]*s+tri[:,:,2]*c-front),axis=-1)
        i,j = np.where((h<=ray)!=(np.roll(h,-1,axis=1)<=ray))
        k = (j+1)%3
        f = (ray-h[i,j])/(h[i,k]-h[i,j])
        lines = (yz[i,j]+f[:,None]*(yz[i,k]-yz[i,j])).reshape(-1,2,2)
        for n,angle in enumerate(np.deg2rad(elevations)):
            # A forward crossing above 1 nm blocks the probe.
            d = lines[:,:,0]*np.cos(angle)-lines[:,:,1]*np.sin(angle)
            cross = (d[:,0]<=0)!=(d[:,1]<=0)
            p,q = d[cross].T
            start,end = lines[cross,:,1].T
            if np.any(start+p/(p-q)*(end-start)>1e-9):
                clear[n] = False
    return clear


def compare(data,decoded=None):
    hashes = json.loads((data/"workcell-web-400-diagonal.json").read_text())["sha256"]
    paths = {"workcell.glb":data/"complex-workcell-001.glb"}
    if decoded is not None:
        paths["decoded.glb"] = decoded
    elevations = [0,5,10,15,20,30,45,60]
    report = {}
    for key,path in paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[key]:
            raise ValueError("Changed workcell")
        scene = trimesh.load_scene(path,process=False)
        cuts = section(scene)
        triangles = scene.to_mesh().triangles
        triangles = triangles[triangles[:,:,1].max(axis=1)>=.770]
        sites = {}
        for name in ("bushing-3-0","bushing-1-4"):
            mask = np.array([clear_angles(triangles,cuts[name],a,elevations) for a in range(0,360,5)])
            paired = mask & np.roll(mask,-18,axis=0)
            sites[name] = [dict(elevation_deg=e,views=int(mask[:,i].sum()),
                                pair_starts_deg=(np.flatnonzero(paired[:,i])*5).tolist())
                           for i,e in enumerate(elevations)]
        name = "bushing-3-0"
        matrix,geometry = scene.graph[name]
        isolated = scene.geometry[geometry].copy().apply_transform(matrix)
        control = {str(a):bool(clear_angles(isolated.triangles,cuts[name],a,[30])[0])
                   for a in (180,270,190,280)}
        report[key] = dict(sha256=hashes[key],sites=sites,isolated_3_0_at_30_deg=control)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decoded",type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"),parser.parse_args().decoded),indent=2))
