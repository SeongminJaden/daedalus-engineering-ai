"""Compare three force readings against the normalized middle share at center 12."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from scripts.measure_platen_compliance import reactions


def minimum_error(source, web):
    """Least symmetric per-channel error admitting a shared three-force reading."""
    if any(v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all()
           for v in (source, web)):
        raise ValueError("Expected finite triples")
    distances, indices = cKDTree(source).query(web, p=np.inf)
    j = int(np.argmin(distances))
    i = int(indices[j])
    return dict(error=float(distances[j]/2), source=i, web=j,
                shared=((source[i]+web[j])/2).tolist())


def force_grid(data, scales=(1.,), window=None, *, evaluate=None, phase_ids=None, phase_pairs=None, tick_indices=None, center=None):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, plan, hulls, hashes = map(read, ("phase-mixed", "phase-readback", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    if center is None:
        center = prior["center"]
    group = slice(center-1, center+2)
    phases = prior["neighbor_shifts_deg"] if phase_pairs is None else phase_pairs
    if phase_ids is not None:
        if phase_pairs is not None:
            raise ValueError("Choose archived phases or explicit pairs")
        phases = [phases[i] for i in phase_ids]
    base = next(row["base_offsets_deg"] for row in plan["results"] if row["center"] == center)
    commands = prior["results"][-1]["commands"]
    ticks = np.array([round(c["command_deg"]*1000) for c in commands])[:,None] + np.arange(-25,26)
    if window is not None:
        command, code = window
        row = ticks[commands.index(next(c for c in commands if c["command_deg"] == command))]
        if code is not None:
            row = row[abs(row-round(code*1000)) <= 4]
        ticks = row[None,:]
    if tick_indices is not None:
        ticks = ticks[:,tick_indices]
    unique, ids = np.unique(ticks.ravel(), return_inverse=True)
    loads = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][group]))
        trials = []
        for left, right in phases:
            offsets = np.asarray(base) + [left,0,right]
            values = []
            for tick in unique:
                lanes = []
                for pts, axis, offset in zip(profiles, axes[group], offsets):
                    z = (pts[:,0]+1j*pts[:,1])*np.exp(1j*np.deg2rad(tick/1000+offset))
                    lanes.append(np.column_stack((z.real,z.imag))+1000*(axis-axes[center]))
                settings = plan["settings"]
                values.append(evaluate(lanes, settings, scales) if evaluate else
                              [scaled_forces(lanes, settings, scale) for scale in scales])
            trials.append(np.asarray(values)[ids].reshape(*ticks.shape,len(scales),3))
        loads[key] = np.asarray(trials)
    return prior, ticks, loads


def scaled_forces(lanes, settings, scale):
    """Rebalance at W = scale * W0, returning forces in units of W0."""
    shares = reactions(lanes, scale*settings["travel_mm"],
                       stiffness_ratios=settings["stiffness_ratios"])["shares"]
    return scale*np.asarray(shares)


def measure(data):
    prior, ticks, loads = force_grid(data)
    center = prior["center"]
    results = []
    for case in prior["results"]:
        count = case["phase_count"]
        rows = []
        for k, cmd in enumerate(case["commands"]):
            for limit in cmd["limits"]:
                code = limit["code_deg"]
                mask = abs(ticks[k]-round(code*1000)) <= 4
                angles = ticks[k,mask]/1000
                a,b = [values[:count,k,mask,:].reshape(-1,3) for values in loads.values()]
                match = minimum_error(a,b)
                i,j = match["source"],match["web"]
                rows.append(dict(command_deg=cmd["command_deg"],code_deg=code,
                                 share_overlap=bool(limit["pairs"]), error=match["error"],
                                 source_phase=i//len(angles),web_phase=j//len(angles),
                                 source_deg=float(angles[i%len(angles)]),web_deg=float(angles[j%len(angles)]),
                                 source=a[i].tolist(),web=b[j].tolist(),shared=match["shared"]))
        results.append(dict(step_deg=case["step_deg"],phase_count=count,rows=rows))
    return dict(job=prior["job"],center=center,channel_error=prior["channel_error"],results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
