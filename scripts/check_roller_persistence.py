"""Paired outer-force ambiguity across the 22.670 degree command window."""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid


def runs(angles,mask):
    edges = np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int)))
    return [[float(angles[i]),float(angles[j-1])] for i,j in edges.reshape(-1,2)]


def study(data):
    ref = json.loads((data/"workcell-web-400-roller-substitution.json").read_text())
    command = 22.670
    prior,ticks,grids = force_grid(data,window=(command,None))
    angles = ticks[0]/1000
    source,web = [grids[k][:,0,:,0,:] for k in ("source","decoded")]
    delta = web-source
    outer = abs(delta[:,:,0]-delta[:,:,2])/4
    full = np.ptp(delta,axis=2)/4
    mask = outer <= ref["channel_error"]
    index = angles.tolist().index(ref["angle_deg"])
    if np.flatnonzero(mask[:,index]).tolist() != ref["rows"][-1]["matching_phases"]:
        raise ValueError("Anchor mismatch")
    rows = []
    for i in np.flatnonzero(mask.any(axis=1)):
        sel = mask[i]
        k = int(np.argmax(np.where(sel,abs(delta[i,:,1]),-1)))
        rows.append(dict(phase=int(i),neighbor_shifts_deg=prior["neighbor_shifts_deg"][i],
                         matches=int(sel.sum()),runs_deg=runs(angles,sel),
                         worst_angle_deg=angles[k],middle_change=delta[i,k,1],
                         source=source[i,k].tolist(),web=web[i,k].tolist()))
    return dict(job=ref["job"],center=ref["center"],command_deg=command,
                channel_error=ref["channel_error"],angles_deg=angles.tolist(),
                phase_count=len(mask),outer_matches=int(mask.sum()),
                full_matches=int((full<=ref["channel_error"]).sum()),
                minimum_full_error=full.min(),rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
