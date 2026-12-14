"""Joint encoder and three-channel load uncertainty for job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_compliance import reactions


def bounds(shares, error):
    """Independent additive errors in units of true total normal load."""
    if (not np.isfinite(error) or error < 0 or shares.ndim != 2 or shares.shape[1] != 3
            or not np.isfinite(shares).all() or np.min(shares) <= error
            or not np.allclose(shares.sum(axis=1), 1., atol=1e-9, rtol=0)):
        raise ValueError("Expected three positive normalized loads above the error bound")
    total = shares.sum(axis=1)
    return (shares[:, 1]-error)/(total+error), (shares[:, 1]+error)/(total-error)


def screen(ticks, source, web, error):
    # Invert 5 millidegree bins with up to 2 millidegrees of sensor error.
    readings = (ticks[:, None] + np.arange(-2, 3) + 2)//5
    _, src_high = bounds(source, error)
    low, high = bounds(web, error)
    certain = np.ones(len(ticks), dtype=bool)
    separate = certain.copy()
    gaps = []
    for code in np.unique(readings):
        ids = (readings == code).any(axis=1)
        floor, ceiling = low[ids].min(), high[ids].max()
        gap = floor - src_high[ids].max()
        gaps.append(float(gap))
        if floor <= .5 < ceiling:
            certain[ids] = False
        if gap <= 0:
            separate[ids] = False
    return dict(resolved=int(certain.sum()), separated=int(separate.sum()), min_gap=min(gaps))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("command-jitter", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    errors = (0., .00001, .00005, .0001, .0005, .001, .05, .055, .06)
    rows = []
    for row in prior["results"]:
        if not row["missed"]:
            continue
        i = row["center"]

        def shares(key, tick):
            lanes = []
            for idx, offset in enumerate(row["offsets_deg"], i-1):
                t = np.deg2rad(tick/1000 + offset)
                c, s = np.cos(t), np.sin(t)
                pts = np.asarray(hulls[key]["xy_mm"][idx])
                lanes.append(pts @ [[c, s], [-s, c]] + 1000*(axes[idx]-axes[i]))
            settings = prior["settings"]
            return reactions(lanes, settings["travel_mm"], stiffness_ratios=settings["stiffness_ratios"])["shares"]

        for shift in row["shifts_steps"]:
            command = round(row["original_deg"]*1000) + shift
            ticks = command + np.arange(-25, 26)
            src, web = [np.array([shares(key, t) for t in ticks]) for key in ("source", "decoded")]
            rows.append(dict(center=i, command_deg=command/1000,
                             screens=[dict(error=e, **screen(ticks, src, web, e)) for e in errors]))
    return dict(job=prior["job"], settings=prior["settings"], encoder_step_deg=.005,
                sensor_error_deg=.002, results=rows)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
