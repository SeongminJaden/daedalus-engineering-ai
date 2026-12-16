"""Check paired horizontal camera sightlines in the archived job 400 assembly."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def section(scene):
    cuts = {}
    for name in sorted(scene.graph.nodes_geometry):
        matrix,key = scene.graph[name]
        mesh = scene.geometry[key].copy().apply_transform(matrix)
        if mesh.bounds[0,1]<.770<mesh.bounds[1,1]:
            segments = trimesh.intersections.mesh_plane(mesh,[0,1,0],[0,.770,0])
            if len(segments):
                cuts[name] = segments[:,:,[0,2]]
    return cuts


def visible(cuts,target):
    names = list(cuts)
    owner = np.repeat(np.arange(len(names)),[len(cuts[n]) for n in names])
    site = names.index(target)
    segments = np.concatenate(list(cuts.values()))
    result = []
    blockers = Counter()
    for deg in range(360):
        t = np.deg2rad(deg)
        c,s = np.cos(t),np.sin(t)
        x = segments[:,:,0]*c+segments[:,:,1]*s
        local = x[owner==site]
        for ray in (local.min()+25e-6,local.max()-25e-6):
            hit = (x[:,0]<=ray)!=(x[:,1]<=ray)
            if not hit.any():
                break
            a,b = x[hit].T
            depth = -segments[hit,:,0]*s+segments[hit,:,1]*c
            z = depth[:,0]+(ray-a)/(b-a)*(depth[:,1]-depth[:,0])
            first = owner[hit][z.argmax()]
            if first!=site:
                blockers[names[first]] += 1
                break
        else:
            result.append(deg)
    views = set(result)
    return dict(first_blockers=dict(blockers.most_common()),visible_deg=result,pairs_deg=[a for a in result if (a+90)%360 in views])


def compare(data,decoded=None):
    hashes = json.loads((data/"workcell-web-400-diagonal.json").read_text())["sha256"]
    paths = {"workcell.glb":data/"complex-workcell-001.glb"}
    if decoded is not None:
        paths["decoded.glb"] = decoded
    report = {}
    for key,path in paths.items():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[key]:
            raise ValueError("Changed workcell")
        cuts = section(trimesh.load_scene(path,process=False))
        report[key] = dict(sha256=hashes[key],sites={n:visible(cuts,n) for n in ("bushing-3-0","bushing-1-4")})
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decoded",type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"),parser.parse_args().decoded),indent=2))
