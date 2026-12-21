"""Bound the overhead check ray's lateral window in the roller gap of WEB 400."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts import workcell_pin_reference_fault as fault
from scripts.measure_bin_rim_sweep import clip
from scripts.measure_roller_visibility import first_hits

PARENT = "746aee8c14a25ecda95d5417d40add3226d14fc5676f9b968e3e702885bbc8c6"
CENTER = fault.CENTER[0]
LIMIT = .006


def deck_check(mesh,center=CENTER):
    top = mesh.bounds[1,1]
    faces = mesh.triangles[(mesh.triangles[:,:,1]==top).all(axis=1)][:,:,[0,2]]
    edges = Counter((tuple(a),tuple(b)) for tri in faces for a,b in zip(tri,np.roll(tri,-1,axis=0)))
    for (a,b),count in edges.items():
        if (np.minimum(a,b)<=center+LIMIT).all() and (np.maximum(a,b)>=center-LIMIT).all():
            if count!=1 or edges[b,a]!=1:
                raise ValueError("Deck boundary inside check window")
    return top


def extrema(triangles,depth,center=CENTER):
    points = []
    for tri in triangles:
        section = clip(tri,2,center[1]-depth,1)
        if len(section):
            points.extend(clip(section,2,center[1]+depth,-1))
    if not points:
        raise ValueError("No roller at requested depth")
    p = np.asarray(points)[:,[0,2]]-center
    if p[:,0].min()<=0<=p[:,0].max():
        raise ValueError("Roller overlaps central axis")
    return p[np.argmin(abs(p[:,0]))]


def window(path,digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Changed scene")
    return local_window(trimesh.load_scene(path,process=False).dump(),CENTER)


def local_window(meshes,center):
    parts = []
    for m in meshes:
        lo,hi = m.bounds[:,[0,2]]
        if (lo<=center+LIMIT).all() and (hi>=center-LIMIT).all():
            parts.append((m.metadata["name"],m))
    bench, = [m for n,m in parts if n=="bench"]
    top = deck_check(bench,center)
    rollers = [(n,m) for n,m in parts if m.bounds[1,1]>top]
    if len(rollers)!=2 or any(not n.startswith("roller-") or m.bounds[0,1]<=top for n,m in rollers):
        raise ValueError("Unexpected obstruction")
    depth,owner = first_hits(parts,1,1,*center.reshape(2,1))
    if owner[0]!="bench" or abs(depth[0]-top)>1e-10:
        raise ValueError("Unverified center")
    return parts,rollers,top


def measure(path,digest):
    parts,rollers,_ = window(path,digest)
    results = []
    for extent in (.0035,.005):
        sides = []
        for name,m in sorted(rollers,key=lambda item:item[1].bounds[0,0]):
            edge = extrema(m.triangles,extent)
            sign = np.sign(edge[0])
            probes = CENTER+edge+np.array([[-sign*1e-6,0],[sign*1e-6,0]])
            _,hits = first_hits(parts,1,1,*probes.T)
            if hits.tolist()!=["bench",name] or abs(edge[0])>=LIMIT:
                raise ValueError("Unconfirmed transition")
            sides.append(dict(name=name,edge_offset_mm=(edge*1000).tolist(),probe_hits=hits.tolist()))
        results.append(dict(z_half_span_mm=extent*1000,sides=sides,
                            lateral_limit_mm=min(abs(s["edge_offset_mm"][0]) for s in sides)))
    return results


def study(directory):
    raw = (fault.tilt.prior.ROOT/"workcell-pin-reference-fault-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT or json.loads(raw)["center_xz_m"]!=CENTER.tolist():
        raise ValueError("Changed reference")
    label = json.loads((fault.tilt.prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    return dict(schema="daedalus.pin_gap.v1",parent_sha256=PARENT,
                source=measure(directory/"workcell.glb",label["source_sha256"]),
                export=measure(directory/"workcell_glb.low.glb",label["export_sha256"]),
                scope="Clip roller triangles to each Z strip and take the nearest X extrema. "
                "Require strictly smaller absolute X shifts. Direct point rays 1 um either side. "
                "No optical blur or camera rotation.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
