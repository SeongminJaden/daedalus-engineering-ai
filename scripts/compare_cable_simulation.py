"""Recheck the fixed inspection sweep on the isolated Simulation export."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_interlocked_chain import inspect
from scripts.workcell_cable_sweep import ROOT, contacts, clip, START, END, HALF_X

DIGEST = "492400b4e672840513a21fed72407930f566796986f717c9f00ac39d7534595d"


def profile(mesh):
    centers=[]
    for x in (.2875,.575,.8625):
        cut=trimesh.intersections.mesh_plane(mesh,[1,0,0],[x,0,0]).reshape(-1,3)
        if not len(cut):
            raise ValueError("Missing cable section")
        center=(cut.min(axis=0)+cut.max(axis=0))/2
        expected=[x,.758+.009*np.cos(4*np.pi*x/1.15),.085]
        if np.linalg.norm(center-expected)>.00025:
            raise ValueError("Cable section outside the registration window")
        centers.append((center*1000).tolist())
    return dict(bounds_mm=(mesh.bounds*1000).tolist(),section_centers_mm=centers,
                sweeps=[dict(clearance_um=h,intervals_s=contacts(mesh.triangles,.085,.770+h*1e-6))
                        for h in (-100,100,500)])


def crown(triangles):
    """Highest surface point inside the swept XZ footprint in world coordinates."""
    bounds=((0,START-HALF_X,END+HALF_X),(2,.083,.087))
    keep=np.ones(len(triangles),dtype=bool)
    for axis,lo,hi in bounds:
        keep &= (triangles[:,:,axis].min(axis=1)<=hi)&(triangles[:,:,axis].max(axis=1)>=lo)
    best=None
    for poly in triangles[keep]:
        if best is not None and poly[:,1].max()<=best[1]:
            continue
        for axis,lo,hi in bounds:
            poly=clip(clip(poly,axis,lo,1),axis,hi,-1)
        if len(poly):
            candidate=poly[poly[:,1].argmax()]
            if best is None or candidate[1]>best[1]:
                best=candidate
    if best is None:
        raise ValueError("No surface inside probe footprint")
    return dict(point_mm=(best*1000).tolist(),clearance_um=float((.7701-best[1])*1e6))


def study(export,render=None):
    result={}
    files=[("source",ROOT/"cable-sweep-001.glb","839c3a8ef512e5d6c9fb768cfc4d152d90dc743e226153e259df4477611a9790"),
                            ("job_617",export,DIGEST)]
    if render is not None:
        files.append(("job_619",render,"38a0fbf3fb157503f9744522a07937a9b47fd6d33bdc4140e47e6eb8ee520f20"))
    for key,path,digest in files:
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Unexpected isolated cable file")
        mesh=trimesh.load_scene(path,process=False).to_mesh()
        result[key]=dict(bytes=path.stat().st_size,**inspect(path),**profile(mesh))
        if render is not None:
            result[key]["crown"]=crown(mesh.triangles)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    parser.add_argument("--render",type=Path)
    args=parser.parse_args()
    print(json.dumps(study(args.export,args.render),indent=2,allow_nan=False))
