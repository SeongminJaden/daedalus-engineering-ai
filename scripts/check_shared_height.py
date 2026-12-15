"""Compare shared height bias and independent spot errors on job 400."""
import argparse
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


def lost_rank_intervals(samples,k,limit=50):
    """Closed biases for which at least one pose has fewer than k hits."""
    values = np.sort(samples.reshape(-1,samples.shape[-1]),axis=1)
    # At least n-k+1 sorted neighbors must fit in the closed inlier band.
    left = np.maximum(-limit,-225-values[:,:k])
    right = np.minimum(limit,225-values[:,values.shape[1]-k:])
    valid = left<=right
    merged = []
    for a,b in sorted(zip(left[valid],right[valid])):
        if not merged or a>merged[-1][1]:
            merged.append([float(a),float(b)])
        else:
            merged[-1][1] = max(merged[-1][1],float(b))
    return merged


def bias_events(views,stops,counts):
    """Evaluate each threshold and the open interval to its right separately."""
    events = {-50.:([],[]),50.:([],[])}
    sizes = [v.shape[-1] for v in views]
    for i,v in enumerate(views):
        for k in range(1,sizes[i]+1):
            for a,b in lost_rank_intervals(v,k):
                events.setdefault(a,([],[]))[0].append(i)
                events.setdefault(b,([],[]))[1].append(i)
    failed = []
    for bias,(starts,ends) in sorted(events.items()):
        for i in starts:
            sizes[i] -= 1
        at = retained(sizes,stops,counts)
        for i in ends:
            sizes[i] += 1
        after = retained(sizes,stops,counts)
        if at<4:
            if not failed or failed[-1][1] is not None:
                failed.append([bias,None])
            if after>=4:
                failed[-1][1] = bias
    if failed and failed[-1][1] is None:
        failed[-1][1] = 50.
    return failed


def study(root,data,*,events=False):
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
    if events:
        previous = (data/"workcell-web-400-shared-height.json").read_bytes()
        hashes["shared-height"] = hashlib.sha256(previous).hexdigest()
        baseline = json.loads(previous)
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
            if events:
                failed = bias_events(views,stops,counts)
                mask = [any(a<=x<=b for a,b in failed) for x in biases]
                if mask!=[s<4 for s in baseline["results"][filename][name]["shared"]]:
                    raise ValueError("Integer bias decisions changed")
                results[filename][name] = failed
                continue
            independent = [retained([int((v>225+e).sum()) for v in floors],stops,counts) for e in range(51)]
            results[filename][name] = dict(shared=scores(views,stops,counts,biases),independent=independent)
    if events:
        return dict(inputs=hashes,domain_um=[-50,50],closed_failure_intervals_um=results)
    return dict(inputs=hashes,stops=stops,counts=counts,bias_um=biases,error_um=list(range(51)),results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events",action="store_true",help="Find closed failure intervals between bias samples")
    events = parser.parse_args().events
    report = study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),events=events)
    print(json.dumps(report,indent=2 if events else None,separators=None if events else (",",":"),allow_nan=False))
