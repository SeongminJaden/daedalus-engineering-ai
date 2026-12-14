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


def frontier(a,b,phases,angles,limit):
    """Nondominated left and right phase-error pairs admitting force overlap."""
    candidates = {}
    for i,source in enumerate(a):
        gaps = abs(phases-phases[i])/2
        for mode,err in errors(b[:,None,:,:]-source[None,:,None,:]).items():
            by_left = candidates.setdefault(mode,{})
            for j in np.flatnonzero(err.min(axis=(1,2))<=limit):
                left,right = gaps[j]
                if left in by_left and by_left[left]["right_deg"]<=right:
                    continue
                u,v = np.unravel_index(err[j].argmin(),err[j].shape)
                by_left[left] = dict(left_deg=left,right_deg=right,error=err[j,u,v],
                      source_phase_deg=phases[i].tolist(),web_phase_deg=phases[j].tolist(),
                      source_deg=angles[u],web_deg=angles[v],
                      source=source[u].tolist(),web=b[j,v].tolist())
    out = {}
    for mode,by_left in candidates.items():
        out[mode] = []
        for _,point in sorted(by_left.items()):
            if not out[mode] or point["right_deg"]<out[mode][-1]["right_deg"]:
                out[mode].append(point)
    return out


def study(data,*,asymmetric=False):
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
            evaluate = frontier if asymmetric else compare
            results = evaluate(a,b,np.array(phases[:count]),ticks[0,idx]/1000,prior["channel_error"])
            rows.append(dict(phase_count=count,endpoint=endpoint,results=results))
    return dict(job=prior["job"],center=prior["center"],channel_error=prior["channel_error"],rows=rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asymmetric",action="store_true",help="Allow different phase errors on the two sides")
    print(json.dumps(study(Path("docs/physical_ai"),asymmetric=parser.parse_args().asymmetric),indent=2,allow_nan=False))
