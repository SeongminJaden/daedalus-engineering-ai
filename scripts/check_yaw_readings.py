"""Sample rigid yaw errors at the six job 400 inspection stops."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_oblique_spots import registration_counts
from scripts.check_site_omission import retained


def study(root,data):
    keys = ("site-recovery","magnitudes","diagonal","yaw-budget")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    plan,archive,control,budget = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (plan["inputs"]["magnitudes"]!=hashes["magnitudes"] or
            any(budget["inputs"][k]!=hashes[k] for k in ("site-recovery","diagonal"))):
        raise ValueError("Changed route or calibration")
    targets = plan["targets"]
    height = budget["standoff_um"]
    case = plan["cases"][-1]
    active = [i for i,n in enumerate(case["counts"]) if n]
    stops = [plan["stops"][i] for i in active]
    counts = [case["counts"][i] for i in active]
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        prior = archive["results"][filename]
        results[filename] = {}
        for target in targets:
            mesh = meshes[target]
            rows = []
            for error in (0,-.15,.15,-1,1,-5,5):
                readings = registration_counts(mesh,pattern,stops,height,archive["step_um"],
                    filename=="workcell.glb",target,prior["poses"],archive["square"],yaw_error=error)
                minima = [int(np.min(readings[tuple(stop)])) for stop in stops]
                rows.append(dict(error_deg=error,minima=minima,retained=retained(minima,stops,counts)))
            results[filename][target] = rows
    return dict(inputs=hashes,targets=targets,standoff_um=height,stops=stops,counts=counts,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
