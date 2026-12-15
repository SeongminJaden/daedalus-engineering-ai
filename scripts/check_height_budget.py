"""Bound independent additive height errors at the six job 400 stops."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_oblique_spots import registration_counts
from scripts.check_site_omission import retained
from scripts.check_three_dropouts import optimize


def rank_floor(samples):
    """Smallest kth largest absolute spot mean across all sampled conditions."""
    return np.sort(samples,axis=-1)[...,::-1].reshape(-1,samples.shape[-1]).min(axis=0)


def score(floors,stops,counts,gate):
    return retained([int((v>gate).sum()) for v in floors],stops,counts)


def recovery(report):
    """Reallocate exposures for a 1 µm residual and check saturation at 2 µm."""
    stops = report["stops"]
    parts = report["results"]["decoded.glb"]
    def minima(error):
        return {name:[sum(x>report["gate_um"]+error for x in rank) for rank in row["rank_floors_um"]]
                for name,row in parts.items()}
    return dict(one_um=optimize(stops,minima(1),list(parts)),
                missing_at_two_um=[k for k,v in minima(2).items() if retained(v,stops,[4]*len(stops))<4])


def study(root,data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("yaw-readings","magnitudes","diagonal")}
    plan,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(plan["inputs"][k]!=hashes[k] for k in ("magnitudes","diagonal")):
        raise ValueError("Changed calibration")
    stops,counts = plan["stops"],plan["counts"]
    gate = 1000*(control["height_gate_mm"]+control["depth_bound_mm"])
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        poses = archive["results"][filename]["poses"]
        results[filename] = {}
        for target,rows in plan["results"][filename].items():
            floors = []
            peak = 0.
            for row in rows:
                rays = registration_counts(meshes[target],pattern,stops,plan["standoff_um"],archive["step_um"],
                    filename=="workcell.glb",target,poses,archive["square"],yaw_error=row["error_deg"],
                    return_departures=True)
                samples = [np.asarray(rays[tuple(stop)]) for stop in stops]
                peak = max(peak,max(float(v.max()) for v in samples))
                ranks = [rank_floor(v) for v in samples]
                if [int((v>gate).sum()) for v in ranks]!=row["minima"]:
                    raise ValueError("Archived counts changed")
                floors = [np.minimum(a,b) for a,b in zip(floors,ranks,strict=True)] if floors else ranks
            # The count changes only at a ranked departure. Equality loses that vote.
            edges = sorted({float(x) for v in floors for x in v if x>gate})
            limit = next((x for x in edges if score(floors,stops,counts,x)<4),None)
            results[filename][target] = dict(peak_um=peak,rank_floors_um=[v.tolist() for v in floors],
                baseline=score(floors,stops,counts,gate),
                exclusive_error_um=None if limit is None else limit-gate)
    report = dict(inputs=hashes,standoff_um=plan["standoff_um"],gate_um=gate,stops=stops,counts=counts,results=results)
    report["recovery"] = recovery(report)
    return report


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
