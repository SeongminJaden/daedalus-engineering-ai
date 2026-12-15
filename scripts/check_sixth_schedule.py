"""Reallocate twenty visits with the proposed sixth job 400 viewing direction."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_height_budget import rank_floor
from scripts.check_oblique_spots import registration_counts


def compare(stops,parts,*,pooled=False):
    angles = [a for a,_ in stops]
    if pooled:
        angles[-1] = 292.5
    directions = np.array([[a==b for b in sorted(set(angles))] for a in angles],dtype=int)
    # A fifth visit cannot improve the four-reading decision. Surplus visits
    # can always move to another stop without reducing the covered set.
    choices = np.indices((5,)*len(stops)).reshape(len(stops),-1).T
    choices = choices[choices.sum(axis=1)==20]
    def assess(gate):
        hits = np.array([[sum(x>gate for x in rank) for rank in rows] for rows in parts.values()])
        totals = (choices[:,None,:]*hits)@directions
        return np.sort(totals,axis=-1)[:,:,:-2].sum(axis=-1)
    edges = sorted({x for rows in parts.values() for rank in rows for x in rank if x>225})
    lo,hi = 0,len(edges)-1
    if not (assess(225)>=4).all(axis=1).any():
        raise ValueError("No feasible baseline")
    while lo<hi:
        mid = (lo+hi)//2
        if (assess(edges[mid])>=4).all(axis=1).any():
            lo = mid+1
        else:
            hi = mid
    limit = edges[lo]
    before = assess(np.nextafter(limit,-np.inf))
    passing = np.flatnonzero((before>=4).all(axis=1))
    best = min(passing,key=lambda i:(np.count_nonzero(choices[i]),choices[i].tolist()))
    after = assess(limit)
    return dict(plans=len(choices),best_at_10_um=int((assess(235)>=4).sum(axis=1).max()),
                exclusive_error_um=limit-225,optimal_count=len(passing),counts=choices[best].tolist(),
                retained=before[best].tolist(),lost_at_limit=[n for n,v in zip(parts,after[best]) if v<4],
                best_at_limit=int((after>=4).sum(axis=1).max()))


def study(root,data):
    keys = ("sixth-direction","bias-allocations","remaining-occlusion","relocated-occlusion",
            "yaw-readings","magnitudes","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    screen,plan,rest,first,yaw,archive,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if screen["inputs"]["bias-allocations"]!=hashes["bias-allocations"] or any(
            plan["inputs"][k]!=hashes[k] for k in keys[2:]):
        raise ValueError("Changed controls")
    decoded = "decoded.glb"
    index = int(np.array(list(screen["floor_um"][decoded].values())).min(axis=0).argmax())
    stop = tuple(screen["eligible"][index])
    if stop!=(303.75,1000) or plan["stops"][-2][0]!=292.5:
        raise ValueError("Changed candidate or comparison direction")
    refs = rest["views"]+[first]
    stops = plan["stops"]+[list(stop)]
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        results[filename] = {}
        for name,rows in yaw["results"][filename].items():
            samples = []
            for row in rows:
                rays = registration_counts(meshes[name],pattern,[stop],yaw["standoff_um"],archive["step_um"],
                    filename=="workcell.glb",name,archive["results"][filename]["poses"],archive["square"],
                    yaw_error=row["error_deg"],return_departures=True)
                samples.append(rays[stop])
            ranks = rank_floor(np.asarray(samples)).tolist()
            if name in screen["targets"] and ranks[0]!=screen["floor_um"][filename][name][index]:
                raise ValueError("Changed screening result")
            results[filename][name] = ranks
    parts = {n:[ref["results"][decoded][n]["floor_um"] for ref in refs]+[v]
             for n,v in results[decoded].items()}
    return dict(inputs=hashes,stops=stops,rank_floors_um=results,
                separate=compare(stops,parts),pooled=compare(stops,parts,pooled=True))


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
