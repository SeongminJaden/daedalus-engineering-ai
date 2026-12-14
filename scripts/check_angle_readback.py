"""Bound load-share predictions from quantized angle readback for six local WEB commands."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def classify(ticks, source, web, step, noise):
    """Round to nearest tick multiple, breaking ties toward increasing angle."""
    if (step < 1 or noise < 0 or ticks.shape != source.shape or ticks.shape != web.shape
            or not np.isfinite(source).all() or not np.isfinite(web).all()):
        raise ValueError("Expected paired finite shares and valid readback parameters")
    readings = ((2*(ticks[:, None]+np.arange(-noise, noise+1))+step)//(2*step))*step
    certain = set()
    gaps = []
    for code in np.unique(readings):
        possible = np.any(readings == code, axis=1)
        hits = web[possible] > .5
        if hits.all() or not hits.any():
            certain.add(int(code))
        gaps.append(float(web[possible].min()-source[possible].max()))
    robust = np.isin(readings, list(certain)).all(axis=1)
    return dict(samples=len(ticks), resolved=int(robust.sum()),
                resolved_misses=int((robust & (web <= .5)).sum()),
                reads=len(gaps), ambiguous_reads=len(gaps)-len(certain), min_gap=min(gaps))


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
    rows = []
    by_origin = {}
    radius = prior["radius_steps"]
    for row in prior["results"]:
        if not row["missed"]:
            continue
        i = row["center"]
        group = slice(i-1, i+2)
        settings = dict(prior["settings"], offsets_deg=row["offsets_deg"])
        for shift, misses in zip(row["shifts_steps"], row["misses_by_command"], strict=True):
            command = round(row["original_deg"]*1000)+shift
            ticks = command + np.arange(-radius, radius+1)
            src, web = [curve(profiles[key][group], axes[group], ticks/1000, settings)
                        for key in ("source", "decoded")]
            if int((web <= .5).sum()) != misses or max(src) > .5:
                raise ValueError("Command replay mismatch")
            screens = [dict(step=step, noise=noise, **classify(ticks, src, web, step, noise))
                       for step in (1, 5, 10, 20, 50) for noise in (0, 2)]
            for screen in screens:
                step, noise = screen["step"], screen["noise"]
                counts = by_origin.setdefault((step, noise), [0]*step)
                for origin in range(step):
                    counts[origin] += classify(ticks-origin, src, web, step, noise)["resolved"]
            rows.append(dict(center=i, command_deg=command/1000, misses=misses, screens=screens))
    totals = [dict(step=step, noise=noise, resolved_by_origin=counts)
              for (step, noise), counts in by_origin.items()]
    return dict(job=prior["job"], tick_deg=.001, radius_steps=radius, results=rows, totals=totals)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
