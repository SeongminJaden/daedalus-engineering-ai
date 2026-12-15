"""Bracket the first possible reserve loss on the reversed job 400 segment."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_return_contact import reach_time
from scripts.check_roll_launch import refine_lead
from scripts.check_scheduled_yaw import head_frame


def study(root,data):
    keys = ("roll-launch","route-witness","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,reference,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(r["inputs"]["diagonal"]!=hashes["diagonal"] for r in (prior,reference)):
        raise ValueError("Changed geometry controls")
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    vertex = np.array(reference["vertex_um"])
    linear = np.linalg.norm(b-a)/1000,50,500
    # Aim the descending corner at the vertex. A single feasible pose bounds
    # the first loss from above without assuming that loss is monotone.
    angles = np.arange(50000,83751)/1000
    theta = np.deg2rad(angles+135)
    directions = np.stack([np.cos(theta),np.sin(theta)],axis=1)
    centers = vertex[[0,2]]-5649.5*directions
    low = np.maximum(0,((centers-a-199.99)/(b-a)).max(axis=1))
    high = np.minimum(1,((centers-a+199.99)/(b-a)).min(axis=1))
    valid = np.flatnonzero(low<=high)
    scenes = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
        uv = triangles[:,:,[0,2]]
        scenes[filename] = triangles[((uv.min(axis=1)<=b+6000)&(uv.max(axis=1)>=a-6000)).all(axis=1)]
    cases = []
    for old in prior["cases"]:
        angular = 33.75,old["roll_deg_s"],360
        bound = refine_lead(scenes["decoded.glb"],a,b,linear,angular,prior["unresolved"],prior["divisions"],split_yaw=True)
        lead,i = min((reach_time(angles[j]-50,*angular)-reach_time(high[j]*linear[0],*linear),j) for j in valid)
        x,z = centers[i]
        pivot = np.array([x,880,z])
        dx,dz = directions[i]
        tilt = np.deg2rad(2)
        frame = head_frame(np.array([dx*np.sin(tilt),np.cos(tilt),dz*np.sin(tilt)]),angles[i])
        gaps = {k:-swept_peak((v-pivot)@frame,np.zeros(2),np.zeros(2),4000) for k,v in scenes.items()}
        cases.append(dict(speed_deg_s=angular[1],bound=bound,witness_lead_ms=1000*lead,
                          fraction=high[i],yaw_deg=angles[i],tracking_error_deg=5,
                          drift_um=(centers[i]-a-high[i]*(b-a)).tolist(),
                          local_um=((vertex-pivot)@frame).tolist(),normal_gap_um=gaps))
    return dict(inputs=hashes,target=reference["target"],cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
