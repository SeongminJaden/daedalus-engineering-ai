"""Bound the entire reversed segment under tighter yaw tracking and unchanged lateral drift."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_travel import center
from scripts.check_return_contact import reach_time
from scripts.check_roll_launch import refine_lead


def study(root,data):
    keys = ("launch-witness","roll-launch","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    witness,launch,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(witness["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed launch controls")
    path = root/"decoded.glb"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=control["sha256"][path.name]:
        raise ValueError("Changed mesh")
    scene = trimesh.load_scene(path,process=False).dump()
    triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    uv = triangles[:,:,[0,2]]
    near = triangles[((uv.min(axis=1)<=b+6000)&(uv.max(axis=1)>=a-6000)).all(axis=1)]
    linear = np.linalg.norm(b-a)/1000,50,500
    cases = []
    for old in witness["cases"]:
        angular = 33.75,old["speed_deg_s"],360
        move = reach_time(linear[0]*old["fraction"],*linear)
        rows = []
        for error in (0,1,2,3,4,4.5,4.9):
            lower = refine_lead(near,a,b,linear,angular,launch["unresolved"],launch["divisions"],
                                split_yaw=True,yaw_error=error)
            # Advance the roll clock until the same actual yaw is attained at the same center.
            upper = 1000*(reach_time(old["yaw_deg"]-45-error,*angular)-move)
            if lower["lead_ms"]>upper or old["normal_gap_um"]["decoded.glb"]>=100:
                raise ValueError("Known shortfall excluded by bound")
            rows.append(dict(yaw_budget_deg=error,first_unresolved_ms=lower["lead_ms"],
                cell=lower["cell"],witness_ms=upper,original_lead_protected=bool(lower["lead_ms"]>old["witness_lead_ms"])))
        cases.append(dict(speed_deg_s=angular[1],original_lead_ms=old["witness_lead_ms"],rows=rows))
    return dict(inputs=hashes,drift_um=200,divisions=512,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
