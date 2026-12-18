"""Recheck the fixed inspection sweep on the isolated Simulation export."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_interlocked_chain import inspect
from scripts.workcell_cable_sweep import ROOT, contacts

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


def study(export):
    result={}
    for key,path,digest in (("source",ROOT/"cable-sweep-001.glb","839c3a8ef512e5d6c9fb768cfc4d152d90dc743e226153e259df4477611a9790"),
                            ("job_617",export,DIGEST)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Unexpected isolated cable file")
        mesh=trimesh.load_scene(path,process=False).to_mesh()
        result[key]=dict(bytes=path.stat().st_size,**inspect(path),**profile(mesh))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
