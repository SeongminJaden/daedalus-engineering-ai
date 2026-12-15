"""Enumerate fixed inspection plans for job 400 with three missing readings."""
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np


def optimize(stops,minima,targets):
    angles = sorted({a for a,_ in stops})
    if len(angles)!=5 or len(stops)>8 or not targets:
        raise ValueError("Expected five directions, at most eight stops and a nonempty target list")
    values = np.array([minima[name] for name in targets],dtype=int)
    triples = list(combinations(angles,3))
    # One direction can lie and one positive direction alone cannot confirm.
    # Repeating a stop more than four times cannot improve a threshold of four.
    matrix = np.stack([values*[a in triple for a,_ in stops] for triple in triples],axis=1)
    best = capped = None
    frontier = np.zeros(4*len(stops)+1,dtype=int)
    ids = np.arange(5**len(stops))
    for start in range(0,len(ids),2048):
        counts = ids[start:start+2048,None]//(5**np.arange(len(stops)))%5
        totals = counts@matrix.reshape(-1,len(stops)).T
        remaining = totals.reshape(len(counts),len(targets),len(triples)).min(axis=2)
        covered = (remaining>=4).sum(axis=1)
        cost = counts.sum(axis=1)
        np.maximum.at(frontier,cost,covered)
        allowed = np.flatnonzero(cost<=17)
        if allowed.size:
            i = allowed[np.argmax(covered[allowed])]
            candidate = -int(covered[i]),int(cost[i]),counts[i].tolist()
            if capped is None or candidate<capped:
                capped = candidate
        for i in np.flatnonzero(covered==len(targets)):
            candidate = int(cost[i]),int(np.count_nonzero(counts[i])),counts[i].tolist()
            if best is None or candidate<best:
                best = candidate
    if best is None:
        raise ValueError("No plan covers every target")
    visits,active,counts = best
    after = (matrix@counts).min(axis=1).tolist()
    return dict(visits=visits,active_stops=active,counts=counts,
                retained_after_two_directions=dict(zip(targets,after)),
                best_with_fewer_visits=int(frontier[:visits].max()),
                best_at_most_17=int(frontier[:18].max()),capped_counts=capped[2],
                capped_confirmed=[k for k,h in zip(targets,(matrix@capped[2]).min(axis=1)) if h>=4])


def study(data):
    raw = (data/"workcell-web-400-magnitudes.json").read_bytes()
    controls = json.loads(raw)["results"]
    if any(any(v) for v in controls["workcell.glb"]["minima"].values()):
        raise ValueError("Source control triggered")
    export = controls["decoded.glb"]
    plan, = [r for r in export["plans"] if r["visits"]==17]
    targets = plan["confirmed"]
    return dict(control_sha256=hashlib.sha256(raw).hexdigest(),stops=export["stops"],
                original_survivors=[k for k in targets if plan["outliers_after_two_directions"][k]>3],
                **optimize(export["stops"],export["minima"],targets))


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2))
