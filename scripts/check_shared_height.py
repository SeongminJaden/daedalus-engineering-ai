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


def rank_events(views):
    """Emit minima at each threshold, then immediately to its right."""
    events = {-50.:([],[]),0.:([],[]),50.:([],[])}
    sizes = [v.shape[-1] for v in views]
    for i,v in enumerate(views):
        for k in range(1,sizes[i]+1):
            for a,b in lost_rank_intervals(v,k):
                events.setdefault(a,([],[]))[0].append(i)
                events.setdefault(b,([],[]))[1].append(i)
    for bias,(starts,ends) in sorted(events.items()):
        for i in starts:
            sizes[i] -= 1
        exact = sizes.copy()
        for i in ends:
            sizes[i] += 1
        yield bias,exact,sizes.copy()


def bias_events(views,stops,counts):
    """Evaluate each threshold and the open interval to its right separately."""
    failed = []
    for bias,exact,right in rank_events(views):
        at = retained(exact,stops,counts)
        after = retained(right,stops,counts)
        if at<4:
            if not failed or failed[-1][1] is not None:
                failed.append([bias,None])
            if after>=4:
                failed[-1][1] = bias
    if failed and failed[-1][1] is None:
        failed[-1][1] = 50.
    return failed


def allocation_study(stops,counts,events):
    """Enumerate positive allocations, saturating each stop at four useful repeats."""
    from itertools import combinations
    plans = np.array([np.diff((0,*cuts,sum(counts))) for cuts in combinations(range(1,sum(counts)),len(stops)-1)])
    capped,weight = np.unique(np.minimum(plans,4),axis=0,return_counts=True)
    choices = np.vstack([capped,counts,[4]*len(stops)])
    limits = np.full((len(choices),2),np.inf)
    directions = np.array([[int(s[0]==a) for a in sorted({s[0] for s in stops})] for s in stops])
    for rows in events.values():
        for bias,hits in rows:
            totals = (choices*hits)@directions
            failed = np.sort(totals,axis=1)[:,:-2].sum(axis=1)<4
            for i,sign in enumerate((-1,1)):
                if bias*sign>=0:
                    limits[failed,i] = np.minimum(limits[failed,i],abs(bias))
    def bounds(pair):
        return [float(x) if np.isfinite(x) else None for x in pair]
    frontier = []
    for pair in np.unique(limits[:-2],axis=0):
        if min(pair)==0 or np.any(np.all(limits[:-2]>=pair,axis=1)&np.any(limits[:-2]>pair,axis=1)):
            continue
        match = np.all(limits[:-2]==pair,axis=1)
        example = plans[np.all(np.minimum(plans,4)==capped[match][0],axis=1)][0]
        frontier.append(dict(loss_magnitudes_um=bounds(pair),allocations=int(weight[match].sum()),example=example.tolist()))
    return dict(stops=stops,counts=counts,allocations=len(plans),passing_zero=int(weight[limits[:-2,0]>0].sum()),
                original=bounds(limits[-2]),saturated=bounds(limits[-1]),frontier=frontier,events=events)


def study(root,data,*,events=False,allocations=False):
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
    if events or allocations:
        previous = (data/"workcell-web-400-shared-height.json").read_bytes()
        hashes["shared-height"] = hashlib.sha256(previous).hexdigest()
        baseline = json.loads(previous)
    results = {}
    if allocations:
        raw_events = (data/"workcell-web-400-bias-events.json").read_bytes()
        hashes["bias-events"] = hashlib.sha256(raw_events).hexdigest()
        prior_events = json.loads(raw_events)["closed_failure_intervals_um"]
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
            if allocations:
                rows = [[b,v] for b,v,_ in rank_events(views)]
                for b,v in rows:
                    expected = any(lo<=b<=hi for lo,hi in prior_events[filename][name])
                    if (retained(v,stops,counts)<4)!=expected:
                        raise ValueError("Threshold mismatch")
                results[filename][name] = rows
                continue
            if events:
                failed = bias_events(views,stops,counts)
                mask = [any(a<=x<=b for a,b in failed) for x in biases]
                if mask!=[s<4 for s in baseline["results"][filename][name]["shared"]]:
                    raise ValueError("Integer bias decisions changed")
                results[filename][name] = failed
                continue
            independent = [retained([int((v>225+e).sum()) for v in floors],stops,counts) for e in range(51)]
            results[filename][name] = dict(shared=scores(views,stops,counts,biases),independent=independent)
    if allocations:
        if any(any(v) for rows in results["workcell.glb"].values() for _,v in rows):
            raise ValueError("Unexpected source hit")
        return dict(inputs=hashes,**allocation_study(stops,counts,results["decoded.glb"]))
    if events:
        return dict(inputs=hashes,domain_um=[-50,50],closed_failure_intervals_um=results)
    return dict(inputs=hashes,stops=stops,counts=counts,bias_um=biases,error_um=list(range(51)),results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--allocations",action="store_true",help="Compare twenty exposures at six fixed stops")
    modes.add_argument("--events",action="store_true",help="Find closed failure intervals between bias samples")
    args = parser.parse_args()
    events = args.events or args.allocations
    report = study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),events=args.events,allocations=args.allocations)
    print(json.dumps(report,indent=2 if events else None,separators=None if events else (",",":"),allow_nan=False))
