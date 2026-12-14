"""Test the frozen three-reading reversal at previously unused phase pairs."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid
from scripts.check_roller_drift import fit


def holdout(phases,ids,step=.25):
    # Eight neighbors of each original match. Neither geometry is used to select them.
    pairs = [(phases[i][0]+a,phases[i][1]+b) for i in ids
             for a,b in product((-step,0.,step),repeat=2) if a or b]
    if set(pairs).intersection(map(tuple,phases)) or len(set(pairs)) != len(pairs):
        raise ValueError("Expected disjoint phase pairs")
    return pairs


def study(data,*,confirm=False):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())
    archive = read("roller-reversal")
    plan = next(r for r in archive["cases"] if r["threshold_ppm"]==10)
    ids = [r["phase"] for r in plan["rows"]]
    pairs = holdout(read("phase-mixed")["neighbor_shifts_deg"],ids)
    if confirm:
        first = set(pairs)
        pairs = holdout(read("phase-mixed")["neighbor_shifts_deg"],ids,.125)
        if first.intersection(pairs):
            raise ValueError("Confirmation pairs overlap the exploratory sample")
    command = read("roller-persistence")["command_deg"]
    _,ticks,loads = force_grid(data,window=(command,None),phase_pairs=pairs)
    if (ticks[0,plan["indices"]]/1000).tolist()!=plan["angles_deg"]:
        raise ValueError("Frozen angle mismatch")
    delta = (loads["decoded"]-loads["source"])[:,0,:,0,:]
    series = (delta[:,:,0]-delta[:,:,2])*250000
    budget = archive["channel_budget_ppm"]

    def assess(y):
        # Every sample must fit the entire bias, drift and residual budget.
        if max(abs(y))>budget:
            return dict(separated=True,reason="amplitude")
        jitter = fit(y,np.linspace(-1,1,len(y)),budget,archive["half_swing_ppm"])["jitter_ppm"]
        return dict(separated=bool(jitter>plan["threshold_ppm"]),reason="residual",ppm=jitter)

    rows = []
    for pair,y in zip(pairs,series):
        short = assess(y[plan["indices"]])
        full = assess(np.r_[y,y[-2::-1]])
        wide = assess(y[[0,-1,0]])
        rows.append(dict(phase_deg=pair,short=short,full=full,wide=wide,
                         outer_ppm=y.tolist(),
                         agreement=short["separated"]==full["separated"]))
    return dict(job=archive["job"],center=archive["center"],angles_deg=plan["angles_deg"],
                threshold_ppm=plan["threshold_ppm"],wide_angles_deg=(ticks[0,[0,-1,0]]/1000).tolist(),rows=rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm",action="store_true",help="Use a separate 0.125 degree phase grid")
    print(json.dumps(study(Path("docs/physical_ai"),confirm=parser.parse_args().confirm),indent=2,allow_nan=False))
