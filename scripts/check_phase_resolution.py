"""Find outer phase readback errors that permit indistinguishable load readings."""
import json
from pathlib import Path

import numpy as np

from scripts.check_discrete_readback import measure as replay


def threshold(ticks, source, web, error, phases):
    """Shared readbacks require both true phases to lie within the sensor bound."""
    if source.shape != web.shape or source.shape != (len(phases), len(ticks)):
        raise ValueError("Expected a paired phase by angle grid")
    codes = (ticks[:, None]+np.arange(-2, 3)+2)//5
    limits = []
    for code in np.unique(codes):
        ids = np.flatnonzero((codes == code).any(axis=1))
        a = source[:, ids][:, :, None, None]
        b = web[:, ids][None, None, :, :]
        # Closed force intervals intersect exactly when these endpoints touch or cross.
        overlap = (np.maximum(a,b)-error)/(1+error) <= (np.minimum(a,b)+error)/(1-error)
        i, j = np.where(overlap.any(axis=(1,3)))
        record = dict(code_deg=float(code/200), pairs=len(i))
        if len(i):
            delta = np.abs(phases[i]-phases[j])/2
            radius = delta.max(axis=1)
            k = int(radius.argmin())
            x, y = int(i[k]), int(j[k])
            u, v = np.argwhere(overlap[x,:,y,:])[0]
            record.update(left_deg=float(delta[:,0].min()), right_deg=float(delta[:,1].min()),
                          both_deg=float(radius[k]), source_phase=x, web_phase=y,
                          shared_readback_deg=((phases[x]+phases[y])/2).tolist(),
                          source_deg=float(ticks[ids[u]]/1000), web_deg=float(ticks[ids[v]]/1000))
        limits.append(record)
    return dict(limits=limits)


def measure(data):
    prior = json.loads((data/'workcell-web-400-phase-readback.json').read_text())
    phases = np.asarray(prior["neighbor_shifts_deg"])
    report = replay(data, lambda t,s,w,e: threshold(t,s,w,e,phases[:len(s)]))
    report["neighbor_shifts_deg"] = phases.tolist()
    return report


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
