"""Compare every four-direction subset with the eight archived job 400 measurements."""
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np


def compare(data):
    keys = ("steps","opposite-steps","perpendicular-steps","cross-steps","step-predictions")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    a,b,c,d,diagonal = map(json.loads,raw.values())
    if diagonal["inputs"]!={k:hashes[k] for k in keys[:-1]} or diagonal["angles_deg"]!=[45,135,225,315]:
        raise ValueError("Changed step inputs")
    sites,values = [],[]
    for group in zip(*(s["rows"] for s in (a,c,b,d,diagonal)),strict=True):
        name = group[0]["site"]
        if any(r["site"]!=name for r in group) or name in sites:
            raise ValueError("Mismatched sites")
        sites.append(name)
        values.append([v for r,q in zip(group[:4],group[4]["observed_um"],strict=True)
                       for v in (r["step_change_um"],q)])
    changes = np.array(values)
    if not np.isfinite(changes).all():
        raise ValueError("Incomplete observations")
    peak = abs(changes).max(axis=1)
    angles = np.arange(8)*45
    rows = []
    for subset in combinations(range(8),4):
        measured = abs(changes[:,subset]).max(axis=1)
        loss = peak-measured
        worst = int(loss.argmax())
        rows.append(dict(angles_deg=angles[list(subset)].tolist(),above_100=int((measured>100).sum()),
                         missed=[sites[i] for i in np.flatnonzero((peak>100)&(measured<=100))],
                         peak_recovered=int((loss==0).sum()),mean_shortfall_um=float(loss.mean()),
                         worst_site=sites[worst],worst_shortfall_um=float(loss[worst])))
    return dict(inputs=hashes,angles_deg=angles.tolist(),sites=sites,changes_um=values,
                above_100=int((peak>100).sum()),subsets=rows)


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
