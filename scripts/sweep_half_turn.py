"""Track middle-roller load error over one turn at a fixed job 400 witness."""
import json
from pathlib import Path

import numpy as np

from scripts.isolate_half_turn import controls, phase_controls
from scripts.measure_platen_compliance import reactions


def summarize(reference, trial, start, limit):
    error = np.abs(trial-reference)
    step = 360/len(error)
    mask = error > limit
    count = int(mask.sum())
    peak = int(error.argmax())
    runs = []
    # Start each run only after a passing sample, including across the seam.
    for i in np.flatnonzero(mask & ~np.roll(mask, 1)):
        n = 1
        while mask[(i+n) % len(mask)]:
            n += 1
        runs.append(dict(first_deg=float((start+i*step) % 360), samples=n))
    if count == len(mask):
        runs.append(dict(first_deg=start, samples=count))
    return dict(samples=len(error), exceeded=count, runs=runs,
                peak=dict(degrees=(start+step*peak) % 360, source=float(reference[peak]),
                          trial=float(trial[peak]), difference=float(error[peak])))


def curve(profiles, axes, angles, witness):
    shares = []
    for angle in angles:
        lanes = []
        for points, xy, offset in zip(profiles, (axes-axes[1])*1000, witness["offsets_deg"], strict=True):
            z = (points[:, 0]+1j*points[:, 1])*np.exp(1j*np.radians(angle+offset))
            lanes.append(np.column_stack((z.real, z.imag))+xy)
        shares.append(reactions(lanes, witness["travel_mm"],
                                stiffness_ratios=witness["stiffness_ratios"])["shares"][1])
    return np.array(shares)


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("half-turn-phase", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    results = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        src = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        web = np.asarray(hulls["decoded"]["xy_mm"][i])
        fit, variants = phase_controls(src[1], web)
        start = row["cases"][0]["degrees"]
        anchor = row["cases"][-1]
        witness = anchor["reports"]["residual"]["worst"]
        angles = start + np.arange(1440)*.25
        ref = curve(src, axes[group], angles, witness)
        reports = {}
        for name, middle in (("web", web), ("center_scale", controls(src[1], web)[1]["residual"]),
                             ("registered", variants["residual"])):
            trial = curve([src[0], middle, src[2]], axes[group], angles, witness)
            if name == "registered":
                j, = np.flatnonzero(angles == anchor["degrees"])
                if not np.allclose([ref[j], trial[j]], [witness["source"], witness["hybrid"]], atol=1e-10, rtol=0):
                    raise ValueError("Anchor replay mismatch")
            reports[name] = [summarize(ref[::k], trial[::k], start, prior["limit"]) for k in (4, 2, 1)]
        results.append(dict(center=i, rotation_deg=fit["grid"][0]["rotation_deg"],
                            anchor_deg=anchor["degrees"], witness=witness, reports=reports))
    return dict(job=prior["job"], limit=prior["limit"], start_deg=start, results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
