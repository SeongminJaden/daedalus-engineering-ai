"""Enclose a tracking budget and replay a counterexample 0.006 degrees above it."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.optimize import brentq

from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_launch_corner import enclose
from scripts.check_return_contact import position,reach_time
from scripts.check_scheduled_yaw import head_frame


def study(root,data):
    keys = ("launch-corner","launch-witness","route-witness","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    corner,witness,reference,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(corner["inputs"][k]!=hashes[k] for k in ("launch-witness","diagonal"))
            or witness["inputs"]["route-witness"]!=hashes["route-witness"]):
        raise ValueError("Changed tracking inputs")
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    distance = np.linalg.norm(b-a)/1000
    vertex = np.array(reference["vertex_um"])
    drift = np.array([199.999,-199.999])
    # Move along the offset feed until the vertex is just inside the reserve.
    def radial(f):
        return vertex[[0,2]]-a-f*(b-a)-drift
    fraction = brentq(lambda f:np.linalg.norm(radial(f))-5643.25,0,1)
    t = reach_time(fraction*distance,distance,50,500)
    x,z = a+fraction*(b-a)+drift
    pivot = np.array([x,880,z])
    tilt = np.deg2rad(2)
    dx,dz = radial(fraction)*np.sin(tilt)/np.linalg.norm(radial(fraction))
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
    for old in witness["cases"]:
        lower = enclose(scenes["decoded.glb"],a,b,old,4.948,bands=128)
        command = 45+position(t+old["witness_lead_ms"]/1000,33.75,old["speed_deg_s"],360)
        frame = head_frame([dx,np.cos(tilt),dz],command+4.954)
        local = (vertex-pivot)@frame
        gaps = {k:float(-swept_peak((v-pivot)@frame,np.zeros(2),np.zeros(2),4000)) for k,v in scenes.items()}
        inside = head_frame([dx,np.cos(tilt),dz],command+4.948)
        control_gap = -swept_peak((scenes["decoded.glb"]-pivot)@inside,np.zeros(2),np.zeros(2),4000)
        if not (control_gap>=100 and lower["resolved"] and max(abs(local[[0,2]]))<4000 and gaps["decoded.glb"]<100<gaps["workcell.glb"]):
            raise ValueError("Tracking bracket not reproduced")
        cases.append(dict(speed_deg_s=old["speed_deg_s"],lead_ms=old["witness_lead_ms"],cells=lower["cells"],
                          control_gap_um=control_gap,command_deg=command,vertex_local_um=local.tolist(),gaps_um=gaps))
    return dict(inputs=hashes,bands=128,resolved_deg=4.948,witness_deg=4.954,drift_um=drift.tolist(),
                fraction=fraction,time_s=t,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
