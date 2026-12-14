"""Bound job 400 sensor separation with uncertain neighboring roller phases."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.check_load_readback import bounds
from scripts.measure_platen_compliance import reactions


def separation(ticks, src, web):
    """An encoder code must separate the meshes for every compatible phase."""
    if src.shape != web.shape or src.ndim != 2 or src.shape[1] != len(ticks):
        raise ValueError("Expected paired phase by angle arrays")
    readings = (ticks[:, None] + np.arange(-2, 3) + 2)//5
    robust = np.ones(len(ticks), dtype=bool)
    worst = None
    for code in np.unique(readings):
        ids = np.flatnonzero((readings == code).any(axis=1))
        s, w = src[:, ids], web[:, ids]
        a, b = np.unravel_index(s.argmax(), s.shape)
        c, d = np.unravel_index(w.argmin(), w.shape)
        gap = float(w[c, d]-s[a, b])
        if gap <= 0:
            robust[ids] = False
        if worst is None or gap < worst["gap"]:
            worst = dict(code_deg=float(code/200), gap=gap,
                         source_phase=int(a), source_deg=float(ticks[ids[b]]/1000), source_upper=float(s[a,b]),
                         web_phase=int(c), web_deg=float(ticks[ids[d]]/1000), web_lower=float(w[c,d]))
    return dict(separated=int(robust.sum()), worst=worst)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("command-jitter", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    error = .0005
    results = []
    for row in prior["results"]:
        if not row["missed"]:
            continue
        i = row["center"]
        group = slice(i-1, i+2)
        shifts = row["shifts_steps"]
        base = round(row["original_deg"]*1000)
        ticks = base + np.array(shifts)[:, None] + np.arange(-25, 26)
        unique, ids = np.unique(ticks.ravel(), return_inverse=True)
        phases, source, web = [], [], []
        for step in (0., .5, 2., 5., 7.5, 10., 15.):
            for left, right in product((-step, 0., step), repeat=2):
                if (left, right) in phases:
                    continue
                phases.append((left, right))
                offsets = np.array(row["offsets_deg"]) + [left, 0, right]
                def trace(key):
                    shares = []
                    for tick in unique:
                        lanes = []
                        for pts, axis, offset in zip(profiles[key][group], axes[group], offsets):
                            t = np.deg2rad(tick/1000 + offset)
                            c, s = np.cos(t), np.sin(t)
                            lanes.append(pts @ [[c,s],[-s,c]] + 1000*(axis-axes[i]))
                        settings = prior["settings"]
                        shares.append(reactions(lanes, settings["travel_mm"],
                                                stiffness_ratios=settings["stiffness_ratios"])["shares"])
                    return bounds(np.array(shares), error)
                source.append(trace("source")[1][ids].reshape(ticks.shape))
                web.append(trace("decoded")[0][ids].reshape(ticks.shape))
            commands = [dict(command_deg=float(t[25]/1000),
                             **separation(t, np.array(source)[:, j], np.array(web)[:, j]))
                        for j, t in enumerate(ticks)]
            results.append(dict(center=i, base_offsets_deg=row["offsets_deg"], step_deg=step,
                                phase_count=len(phases), commands=commands))
    return dict(job=prior["job"], settings=prior["settings"], channel_error=error,
                neighbor_shifts_deg=phases, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
