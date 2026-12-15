"""Screen new 0 degree stops for job 400 at 2 µm residual height error."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_height_budget import rank_floor
from scripts.check_oblique_spots import registration_counts
from scripts.check_site_omission import retained
from scripts.check_three_dropouts import optimize


def study(root,data):
    keys = ("height-budget","yaw-readings","magnitudes","diagonal","site-recovery")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    prior,yaw,archive,control,plan = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(prior["inputs"][k]!=hashes[k] for k in keys[1:4])
            or yaw["inputs"]["site-recovery"]!=hashes["site-recovery"]):
        raise ValueError("Changed controls")
    stops = prior["stops"]
    target, = prior["recovery"]["missing_at_two_um"]
    gate = prior["gate_um"]+2
    minima = {name:[sum(v>gate for v in rank) for rank in row["rank_floors_um"]]
              for name,row in prior["results"]["decoded.glb"].items()}
    unused = [s for s in plan["stops"] if s not in stops]
    # Even perfect readings at these stops still share the existing directions.
    optimistic = retained(minima[target]+[4]*len(unused),stops+unused,[4]*len(plan["stops"]))
    candidates = [[0,x] for x in range(-1000,1001,250) if [0,x] not in stops]
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    def sample(filename,mesh,name,views):
        poses = archive["results"][filename]["poses"]
        floors = []
        for row in yaw["results"][filename][name]:
            rays = registration_counts(mesh,pattern,views,prior["standoff_um"],archive["step_um"],
                filename=="workcell.glb",name,poses,archive["square"],yaw_error=row["error_deg"],
                return_departures=True)
            ranks = [rank_floor(np.asarray(rays[tuple(stop)])) for stop in views]
            floors = [np.minimum(a,b) for a,b in zip(floors,ranks,strict=True)] if floors else ranks
        return [v.tolist() for v in floors]
    meshes = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes[filename] = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
    screen = sample("decoded.glb",meshes["decoded.glb"][target],target,candidates)
    passing = [s for s,v in zip(candidates,screen,strict=True) if max(v)>gate]
    results = {}
    if passing:
        for filename,scene in meshes.items():
            results[filename] = {name:sample(filename,scene[name],name,passing) for name in minima}
    plans = []
    for i,stop in enumerate(passing):
        expanded = {name:v+[sum(x>gate for x in results["decoded.glb"][name][i])] for name,v in minima.items()}
        plans.append(dict(stop=stop,**optimize(stops+[stop],expanded,list(minima))))
    return dict(inputs=hashes,target=target,gate_um=gate,unused=unused,optimistic_retained=optimistic,
                stops=stops,minima=minima,candidates=candidates,screen=screen,results=results,plans=plans)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
