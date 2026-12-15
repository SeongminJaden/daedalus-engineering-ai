"""Restore individual source profiles at ambiguous matched roller settings."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid, scaled_forces
from scripts.check_middle_readout import errors


def compare_peaks(source,candidate,phases,angles):
    """Paired load changes and reversals of illustrative per-roller capacity checks."""
    a,b = source.max(axis=-1),candidate.max(axis=-1)
    extrema = []
    for name,delta in zip(("left","middle","right","peak"),[*np.moveaxis(candidate-source,-1,0),b-a]):
        for index in (delta.argmin(),delta.argmax()):
            i,j = np.unravel_index(index,delta.shape)
            extrema.append(dict(metric=name,delta=delta[i,j],phase_deg=phases[i],angle_deg=angles[j],
                                source=source[i,j].tolist(),candidate=candidate[i,j].tolist()))
    thresholds = [dict(limit=t,source_only_over=int(((a>t)&(b<=t)).sum()),
                       candidate_only_over=int(((b>t)&(a<=t)).sum())) for t in (.35,.375,.4)]
    return dict(peak_roll_changes=int((source.argmax(axis=-1)!=candidate.argmax(axis=-1)).sum()),
                thresholds=thresholds,extrema=extrema)


def study(data,*,peaks=False):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    locked = read("phase-locked-13")
    center = locked["center"]
    phases = read("phase-mixed")["neighbor_shifts_deg"]
    for sample in ("holdout","confirm"):
        phases.extend(r["phase_deg"] for r in read("reversal-"+sample)["rows"])
    command = read("roller-persistence")["command_deg"]
    _,ticks,loads = force_grid(data,window=(command,None),phase_pairs=phases,
                               tick_indices=np.r_[0:9,-9:0],center=center)
    threshold = locked["channel_error"]
    source,web = (loads[k][:,0,:,0,:] for k in ("source","decoded"))
    matches = errors(web-source)["all_pairs"]<=threshold
    if [int(x.sum()) for x in np.split(matches,2,axis=1)] != [r["results"]["all_pairs"]["matches"] for r in locked["rows"]]:
        raise ValueError("Matched controls changed")

    plan,hulls = read("phase-readback"),read("roller-hulls")
    axes = np.array(read("roller-width")["axes_xy_m"])
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    rows = []
    restored = np.empty(matches.shape)
    hybrid = np.empty_like(source)
    for i,j in np.ndindex(matches.shape):
        angle = ticks[0,j]/1000
        left,right = phases[i]
        lanes = []
        for k,shift in enumerate([left,0,right]):
            index = center+k-1
            t = np.deg2rad(angle+base[k]+shift)
            c,s = np.cos(t),np.sin(t)
            lanes.append({key:np.array(hulls[name]["xy_mm"][index]) @ [[c,s],[-s,c]]
                          +1000*(axes[index]-axes[center]) for key,name in (("S","source"),("W","decoded"))})
        limits = {}
        for mask in (product("SW",repeat=3) if matches[i,j] else ["WWS"]):
            forces = scaled_forces([lane[m] for lane,m in zip(lanes,mask)],plan["settings"],1.)
            key = "".join(mask)
            if key in ("SSS","WWW"):
                np.testing.assert_allclose(forces,(source if key=="SSS" else web)[i,j],rtol=0,atol=1e-9)
            if key=="WWS":
                hybrid[i,j] = forces
            limits[key] = errors(forces-source[i,j])["all_pairs"]
        restored[i,j] = limits["WWS"]
        if matches[i,j]:
            rows.append(dict(phase_deg=phases[i],angle_deg=angle,errors=limits))
    if peaks:
        return dict(job=locked["job"],center=center,settings=int(matches.size),
                    comparisons={k:compare_peaks(source,v,phases,ticks[0]/1000)
                                 for k,v in (("WWW",web),("WWS",hybrid))})
    counts = {k:sum(int(r["errors"][k]<=threshold) for r in rows) for k in rows[0]["errors"]}
    i,j = np.unravel_index(restored.argmin(),restored.shape)
    summary = dict(by_window=[int((x<=threshold).sum()) for x in np.split(restored,2,axis=1)],
                   phase_count=int((restored<=threshold).any(axis=1).sum()),
                   minimum=dict(phase_deg=phases[i],angle_deg=ticks[0,j]/1000,error=restored[i,j]))
    return dict(job=locked["job"],center=center,channel_error=threshold,settings=int(matches.size),
                overlaps=counts,rows=rows,right_restored=summary)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--peaks",action="store_true",help="Compare per-roller peaks across all matched settings")
    print(json.dumps(study(Path("docs/physical_ai"),peaks=parser.parse_args().peaks),indent=2,allow_nan=False))
