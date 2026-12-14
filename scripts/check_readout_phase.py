"""How close can two different neighbor phase pairs be when sensor predictions overlap?"""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid
from scripts.check_middle_readout import errors


def compare(a,b,phases,angles,limit):
    """Return the first shared phase uncertainty for each force difference."""
    best = {}
    for i,source in enumerate(a):
        distance = np.max(abs(phases-phases[i]),axis=1)/2
        for key,err in errors(b[:,None,:,:]-source[None,:,None,:]).items():
            threshold = err.min(axis=(1,2))
            match = np.flatnonzero(threshold<=limit)
            if not len(match):
                continue
            j = int(match[distance[match].argmin()])
            radius = float(distance[j])
            if key in best and radius >= best[key]["radius_deg"]:
                continue
            u,v = np.unravel_index(err[j].argmin(),err[j].shape)
            best[key] = dict(radius_deg=radius,error=threshold[j],
                             common_phase_deg=((phases[i]+phases[j])/2).tolist(),
                             source_phase_deg=phases[i].tolist(),web_phase_deg=phases[j].tolist(),
                             source_deg=angles[u],web_deg=angles[v],
                             source=source[u].tolist(),web=b[j,v].tolist())
    return {key:best.get(key) for key in errors(np.zeros(3))}


def study(data):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    phases = read("phase-mixed")["neighbor_shifts_deg"]
    n = len(phases)
    for sample in ("holdout","confirm"):
        phases.extend(r["phase_deg"] for r in read("reversal-"+sample)["rows"])
    if len(set(map(tuple,phases)))!=len(phases):
        raise ValueError("Duplicate phase pair")
    prior,ticks,loads = force_grid(data,window=(read("roller-persistence")["command_deg"],None),
                                  phase_pairs=phases)
    rows = []
    for count in (n,len(phases)):
        for endpoint,idx in (("low",slice(0,9)),("high",slice(-9,None))):
            a,b = [loads[k][:count,0,idx,0,:] for k in ("source","decoded")]
            results = compare(a,b,np.array(phases[:count]),ticks[0,idx]/1000,prior["channel_error"])
            rows.append(dict(phase_count=count,endpoint=endpoint,results=results))
    return dict(job=prior["job"],center=prior["center"],channel_error=prior["channel_error"],rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
