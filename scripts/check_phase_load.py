"""Compare two phase-accuracy allocations under independent total loads."""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid
from scripts.check_middle_readout import errors


def minima(source,web,phases,angles,scales,bounds):
    results = {}
    for i,a in enumerate(source):
        ids = np.flatnonzero((abs(phases-phases[i])<=2*np.asarray(bounds)).all(axis=1))
        delta = web[ids,None,:,:]-a[None,:,None,:]
        for key,values in errors(delta).items():
            minimum = values.min()
            if key in results and minimum>=results[key]["error"]:
                continue
            j,u,v = np.unravel_index(values.argmin(),values.shape)
            def witness(k,index,forces):
                tick,scale = divmod(int(index),len(scales))
                return dict(phase_deg=phases[k].tolist(),angle_deg=angles[tick],
                            load_ratio=scales[scale],forces=forces.tolist())
            results[key] = dict(error=minimum,source=witness(i,u,a[u]),
                                web=witness(ids[j],v,web[ids[j],v]))
    return results


def study(data,center=12,*,matched=False):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    phases = read("phase-mixed")["neighbor_shifts_deg"]
    for sample in ("holdout","confirm"):
        phases.extend(r["phase_deg"] for r in read("reversal-"+sample)["rows"])
    scales = [1.] if matched else [.998,1.,1.002]
    command = read("roller-persistence")["command_deg"]
    prior,ticks,loads = force_grid(data,scales,(command,None),phase_pairs=phases,
                                  tick_indices=np.r_[0:9,-9:0],center=center)
    rows = []
    for endpoint,s in (("low",slice(0,9)),("high",slice(9,18))):
        if matched:
            a,b = [loads[key][:,0,s,0,:] for key in ("source","decoded")]
            delta = b-a
            metrics = errors(delta)
            metrics["absolute"] = abs(delta).max(axis=-1)/2
            results = {}
            for key,values in metrics.items():
                i,j = np.unravel_index(values.argmin(),values.shape)
                results[key] = dict(error=values[i,j],matches=int((values<=prior["channel_error"]).sum()),
                                     phase_deg=phases[i],angle_deg=ticks[0,s][j]/1000,
                                     source=a[i,j].tolist(),web=b[i,j].tolist())
            rows.append(dict(endpoint=endpoint,results=results))
            continue
        for levels in ([1.],scales):
            subset = slice(1,2) if len(levels)==1 else slice(None)
            a,b = [loads[key][:,0,s,subset,:].reshape(len(phases),-1,3)
                   for key in ("source","decoded")]
            for bounds in ([1.,3.],[3.,1.]):
                limits = minima(a,b,np.array(phases),ticks[0,s]/1000,levels,bounds)
                rows.append(dict(endpoint=endpoint,scales=levels,bounds_deg=bounds,results=limits))
    return dict(job=prior["job"],center=center,channel_error=prior["channel_error"],
                phase_count=len(phases),rows=rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--center",type=int,choices=(12,13),default=12)
    parser.add_argument("--matched",action="store_true",help="Lock phases, angles and nominal loads")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
