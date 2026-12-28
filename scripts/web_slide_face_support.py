"""Full-face registration allowance at first touch with the source slide travel reapplied."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse

PINS = {"source":"971d29cff6eedb0780474d30a48cb25d0771e3b71085d3ec74845acd3b1274b4",
        "export":"71e155fd3f31d5ae93c8a056d36793f5c85059cc10e548945d0a03c90a353d3f"}


def face(triangles, direction):
    x=triangles[:,:,0]
    plane=x.max() if direction>0 else x.min()
    facing=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])[:,0]*direction>0
    faces=triangles[(np.abs(x-plane)<=1e-7).all(axis=1)&facing]
    if not len(faces):
        raise ValueError("No oriented planar face at axial support plane")
    return float(plane),rectangle(faces[:,:,1:])


def rectangle(tris):
    """Certify two non-overlapping triangles spanning one axis-aligned rectangle."""
    vertices=np.unique(tris.reshape(-1,2),axis=0)
    lo,hi=vertices.min(0),vertices.max(0)
    corners={(y,z) for y in (lo[0],hi[0]) for z in (lo[1],hi[1])}
    if len(tris)!=2 or len(corners)!=4 or {tuple(v) for v in vertices}!=corners:
        raise ValueError("Support face is not a two-triangle rectangle")
    sets=[set(map(tuple,t)) for t in tris]
    shared=sorted(sets[0]&sets[1])
    if any(len(t)!=3 for t in sets) or len(shared)!=2 or np.any(np.subtract(*shared)==0):
        raise ValueError("Support triangles do not share a diagonal")
    return np.array([lo,hi])


def coverage(pad,stop):
    paddim=pad[1]-pad[0]
    stopdim=stop[1]-stop[0]
    overlap=np.maximum(0,np.minimum(pad[1],stop[1])-np.maximum(pad[0],stop[0]))
    clearances=np.stack((pad[0]-stop[0],stop[1]-pad[1]))
    side,axis=np.unravel_index(clearances.argmin(),clearances.shape)
    gap=float(clearances[side,axis])
    return dict(complete=gap>=0,overlap_mm2=float(np.prod(overlap)),
                pad_area_mm2=float(np.prod(paddim)),stop_area_mm2=float(np.prod(stopdim)),
                allowance_mm=gap if gap>=0 else None,
                limiting_offset_direction=("+" if side else "-")+"YZ"[axis] if gap>=0 else None)


def measure(blob):
    scene=trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    planes=[]
    for name,sgn in [("carriage",1),("stop",-1)]:
        transform,geometry=scene.graph[name]
        mesh=scene.geometry[geometry].copy().apply_transform(transform)
        planes.append(face(mesh.triangles*1000,sgn))
    (x,pad),(y,stop)=planes
    return dict(animation_clips=len(parse(blob)[0].get("animations",[])),axial_travel_to_planes_mm=y-x,
                **coverage(pad,stop))


def report(folder):
    rows={}
    for k,name in (("source","animated-slide.glb"),("export","animated-slide_glb.low.glb")):
        blob=(folder/name).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=PINS[k]:
            raise ValueError("Changed job 407 asset")
        rows[k]=measure(blob)
    return dict(job=407,pins=PINS,cases=rows,allowance_change_um=1000*(rows["export"]["allowance_mm"]-rows["source"]["allowance_mm"]),
                scope="Static coplanar faces after externally supplying axial translation. Allowance is the largest "
                      "disk of lateral YZ translations maintaining full carriage-face coverage. No contact pressure, "
                      "clamping tolerance or retained animation is inferred.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=Path("artifacts/beta/animated-slide-001"))
    print(json.dumps(report(parser.parse_args().folder),sort_keys=True,indent=2,allow_nan=False))
