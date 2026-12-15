"""Compare shared height bias and independent spot errors on job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_height_budget import rank_floor
from scripts.check_oblique_spots import registration_counts
from scripts.check_site_omission import retained


def scores(views,stops,counts,biases):
    """A shared bias shifts all signed readings before taking absolute values."""
    result = []
    for bias in biases:
        minima = [int((np.abs(v+bias)>225).sum(axis=-1).min()) for v in views]
        result.append(retained(minima,stops,counts))
    return result


def study(root,data):
    keys = ("remaining-occlusion","relocated-occlusion","height-recovery","yaw-readings","magnitudes","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    remaining,first,plan,yaw,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(parent["inputs"][key]!=hashes[key] for parent in (first,remaining) for key in keys[2:]):
        raise ValueError("Changed controls")
    choice, = plan["plans"]
    stops = [s for s,n in zip(plan["stops"]+[choice["stop"]],choice["counts"],strict=True) if n]
    counts = [n for n in choice["counts"] if n]
    refs = remaining["views"]+[dict(stop=choice["stop"],**first)]
    if stops!=[v["stop"] for v in refs]:
        raise ValueError("Unexpected stop order")
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    biases = list(range(-50,51))
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        results[filename] = {}
        for name,rows in yaw["results"][filename].items():
            buckets = [[] for _ in stops]
            for row in rows:
                rays = registration_counts(meshes[name],pattern,stops,yaw["standoff_um"],archive["step_um"],
                    filename=="workcell.glb",name,archive["results"][filename]["poses"],archive["square"],
                    yaw_error=row["error_deg"],return_departures="signed")
                for bucket,stop in zip(buckets,stops,strict=True):
                    bucket.append(rays[tuple(stop)])
            views = [np.asarray(b) for b in buckets]
            floors = [rank_floor(abs(v)) for v in views]
            for ref,floor in zip(refs,floors,strict=True):
                prior = ref["results"][filename][name]
                if prior["max_delta_um"]!=0 or not np.allclose(floor,prior["floor_um"],atol=1e-9,rtol=0):
                    raise ValueError("Scene mismatch")
            independent = [retained([int((v>225+e).sum()) for v in floors],stops,counts) for e in range(51)]
            results[filename][name] = dict(shared=scores(views,stops,counts,biases),independent=independent)
    return dict(inputs=hashes,stops=stops,counts=counts,bias_um=biases,error_um=list(range(51)),results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     separators=(",",":"),allow_nan=False))
