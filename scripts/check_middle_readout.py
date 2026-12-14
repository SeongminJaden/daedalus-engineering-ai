"""Compare common-zero-invariant roller readouts on two held-out phase grids."""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid


def errors(delta):
    """Symmetric per-channel error allowing equal differences in two readings."""
    left,middle,right = np.moveaxis(delta,-1,0)
    return dict(outer=abs(left-right)/4,left_middle=abs(left-middle)/4,
                middle_right=abs(middle-right)/4,all_pairs=np.ptp(delta,axis=-1)/4)


def study(data):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    command = read("roller-persistence")["command_deg"]
    results = []
    for sample in ("holdout","confirm","baseline"):
        if sample=="baseline":
            phases = read("phase-mixed")["neighbor_shifts_deg"]
        else:
            ref = read("reversal-"+sample)
            phases = [r["phase_deg"] for r in ref["rows"]]
        prior,ticks,loads = force_grid(data,window=(command,None),phase_pairs=phases)
        a,b = [loads[k][:,0,:,0,:] for k in ("source","decoded")]
        d = b-a
        if sample!="baseline":
            np.testing.assert_allclose((d[:,:,0]-d[:,:,2])*250000,
                                       [r["outer_ppm"] for r in ref["rows"]],atol=1e-6,rtol=0)
        rows = []
        for endpoint,idx in (("low",np.arange(9)),("high",np.arange(-9,0))):
            source,web = a[:,idx],b[:,idx]
            for matched in (True,False):
                delta = web[:,None,:,:]-source[:,:,None,:]
                if matched:
                    delta = (web-source)[:,:,None,:]
                for key,values in errors(delta).items():
                    p,i,j = np.unravel_index(values.argmin(),values.shape)
                    if matched:
                        j = i
                    rows.append(dict(endpoint=endpoint,matched=matched,readout=key,
                          comparisons=values.size,ambiguous=int(np.sum(values<=prior["channel_error"])),
                          ambiguous_phases=int((values.min(axis=(1,2))<=prior["channel_error"]).sum()),
                          minimum_error=values.min(),phase_deg=phases[p],
                          source_angle_deg=ticks[0,idx[i]]/1000,web_angle_deg=ticks[0,idx[j]]/1000,
                          source=source[p,i].tolist(),web=web[p,j].tolist()))
        results.append(dict(sample=sample,job=prior["job"],center=prior["center"],
                            channel_error=prior["channel_error"],rows=rows))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
