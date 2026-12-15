"""Screen an additional job 400 inspection direction for the two limiting bushings."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_oblique_spots import registration_counts


def study(root,data):
    keys = ("bias-allocations","yaw-readings","magnitudes","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,yaw,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(prior["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed inputs")
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    active = {a for a,_ in prior["stops"]}
    stops = [(a,x) for a in np.arange(0,360,11.25).tolist() if a not in active for x in range(-1000,1001,250)]
    targets = ["bushing-2-1","bushing-2-5"]
    def sample(filename,mesh,name,views,full):
        poses = archive["results"][filename]["poses"] if full else [(0,0)]
        errors = [r["error_deg"] for r in yaw["results"][filename][name]] if full else [0]
        minima = np.full(len(views),np.inf)
        for error in errors:
            readings = registration_counts(mesh,pattern,views,yaw["standoff_um"],archive["step_um"],
                filename=="workcell.glb",name,poses,archive["square"],yaw_error=error,return_departures=True)
            minima = np.minimum(minima,[np.max(readings[s],axis=-1).min() for s in views])
        return minima
    meshes = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes[filename] = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
    decoded = "decoded.glb"
    nominal = np.array([sample(decoded,meshes[decoded][name],name,stops,False) for name in targets]).T
    # Requiring one reliable reading on both targets under ±10 µm independent error.
    eligible = [s for s,row in zip(stops,nominal,strict=True) if row.min()>235]
    results = {}
    if eligible:
        for filename,scene in meshes.items():
            results[filename] = {name:sample(filename,scene[name],name,eligible,True).tolist() for name in targets}
    return dict(inputs=hashes,targets=targets,stops=stops,nominal_um=nominal.tolist(),eligible=eligible,
                floor_um=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
