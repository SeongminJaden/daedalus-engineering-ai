"""Construct a near-corner witness for the job 400 arbitrary-yaw clearance bound."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import trimesh

from scripts.check_field_clearance import swept_peak


def corner_pose(a,b,vertex,height,tilt_deg=2):
    """Place the vertex projection 1 µm inside the downhill diagonal tip."""
    c,s = math.cos(math.radians(tilt_deg)),math.sin(math.radians(tilt_deg))
    distance = (4000*math.sqrt(2)-1-(height-vertex[1])*s)/c
    direction = b-a
    target = vertex[[0,2]]
    foot = (target-a)@direction/(direction@direction)
    residual = target-a-foot*direction
    square = (distance**2-residual@residual)/(direction@direction)
    if square<0:
        raise ValueError("The vertex cannot reach the corner")
    t, = [f for f in (foot-math.sqrt(square),foot+math.sqrt(square)) if 0<=f<=1]
    x,z = a+t*direction
    pivot = np.array([x,height,z])
    u = np.array([target[0]-x,0,target[1]-z])/distance
    vertical = np.array([0,1,0])
    downhill = c*u-s*vertical
    normal = s*u+c*vertical
    cross = np.cross(downhill,normal)
    frame = np.column_stack(((downhill-cross)/math.sqrt(2),normal,(downhill+cross)/math.sqrt(2)))
    return pivot,frame,t


def study(root,data):
    keys = ("recovery-routes","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    routes,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if hashes["diagonal"]!=routes["inputs"]["diagonal"]:
        raise ValueError("Control changed")
    a,b = np.array(routes["paths_um"]["serial"][2:4])
    if not np.allclose([b,a],routes["paths_um"]["concurrent"][2:4]):
        raise ValueError("Expected a shared reversed leg")
    origin = np.array([870000,787000,-620000])
    meshes = {}
    for name,digest in control["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        meshes[name] = trimesh.load_scene(path,process=False).dump()
    target = "bushing-3-4"
    part, = [m for m in meshes["decoded.glb"] if m.metadata["name"]==target]
    vertices = part.vertices*1e6-origin
    vertex = vertices[vertices[:,1].argmax()]
    pivot,frame,t = corner_pose(a,b,vertex,931-50)
    results = {}
    for name,scene in meshes.items():
        triangles = np.concatenate([m.triangles for m in scene])*1e6-origin
        uv = triangles[:,:,[0,2]]-pivot[[0,2]]
        near = triangles[((uv.min(axis=1)<=6000)&(uv.max(axis=1)>=-6000)).all(axis=1)]
        cases = []
        for standoff in (930,931):
            center = pivot+[0,standoff-931,0]
            local = (vertex-center)@frame
            if np.abs(local[[0,2]]).max()>=4000:
                raise ValueError("Vertex outside the underside")
            gap = -swept_peak((near-center)@frame,np.zeros(2),np.zeros(2),4000)
            cases.append(dict(standoff_um=standoff,normal_gap_um=gap))
        results[name] = cases
    return dict(inputs=hashes,target=target,leg_index=2,serial_fraction=t,concurrent_fraction=1-t,
                vertex_um=vertex.tolist(),pivot_at_931_um=pivot.tolist(),frame=frame.tolist(),
                tilt_deg=2,vertical_shift_um=-50,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
