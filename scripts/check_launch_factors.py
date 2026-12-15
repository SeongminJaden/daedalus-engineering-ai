"""Separate lateral registration and yaw errors at the job 400 early launch witness."""
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_scheduled_yaw import head_frame


def study(root,data):
    keys = ("launch-witness","route-witness","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    launch,reference,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(launch["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed witness inputs")
    pose,other = launch["cases"]
    if any(pose[k]!=other[k] for k in ("fraction","yaw_deg","tracking_error_deg","drift_um")):
        raise ValueError("Motion cases require separate poses")
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    nominal = a+pose["fraction"]*(b-a)
    vertex = np.array(reference["vertex_um"])
    delta = vertex[[0,2]]-nominal-pose["drift_um"]
    tilt = np.deg2rad(2)
    dx,dz = delta*np.sin(tilt)/np.linalg.norm(delta)
    normal = [dx,np.cos(tilt),dz]
    scenes = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
        uv = triangles[:,:,[0,2]]
        near = ((uv.min(axis=1)<=nominal+6000)&(uv.max(axis=1)>=nominal-6000)).all(axis=1)
        scenes[filename] = triangles[near]
    def evaluate(x,z,yaw):
        u,v = nominal+np.array(pose["drift_um"])*[x,z]
        pivot = np.array([u,880,v])
        frame = head_frame(normal,pose["yaw_deg"]-(1-yaw)*pose["tracking_error_deg"])
        local = (vertex-pivot)@frame
        gaps = {k:float(-swept_peak((tri-pivot)@frame,np.zeros(2),np.zeros(2),4000)) for k,tri in scenes.items()}
        return dict(scales=[x,z,yaw],vertex_um=local.tolist(),edge_margin_um=float(4000-max(abs(local[[0,2]]))),
                    gaps_um=gaps)
    rows = [evaluate(*scales) for scales in product((0,1),repeat=3)]
    if any(abs(rows[-1]["gaps_um"][k]-g)>1e-7 for k,g in pose["normal_gap_um"].items()):
        raise ValueError("Original witness changed")
    axes = ["x","z","yaw"]
    brackets = {}
    for i,axis in enumerate(axes):
        def vary(scale):
            values = [1.,1.,1.]
            values[i] = scale
            return evaluate(*values)
        lo,hi = vary(0.),rows[-1]
        if not lo["gaps_um"]["decoded.glb"]>=100>hi["gaps_um"]["decoded.glb"]:
            raise ValueError("Expected opposite decisions")
        # Retain a local crossing without assuming a unique threshold.
        for _ in range(20):
            mid = vary((lo["scales"][i]+hi["scales"][i])/2)
            if mid["gaps_um"]["decoded.glb"]>=100:
                lo = mid
            else:
                hi = mid
        magnitude = abs((pose["drift_um"]+[pose["tracking_error_deg"]])[i])
        brackets[axis] = dict(pass_magnitude=magnitude*lo["scales"][i],fail_magnitude=magnitude*hi["scales"][i],
                              pass_gap_um=lo["gaps_um"]["decoded.glb"],fail_gap_um=hi["gaps_um"]["decoded.glb"])
    return dict(inputs=hashes,normal=normal,axes=axes,rows=rows,crossings=brackets)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
