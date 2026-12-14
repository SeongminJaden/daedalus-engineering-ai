"""Compare complete job 400 WEB triplets to isolated middle and neighbor changes."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def compare(angles, source, middle, neighbors, web):
    if any(x.shape != angles.shape or not np.isfinite(x).all() for x in (source, middle, neighbors, web)):
        raise ValueError("Expected paired finite load shares")
    masks = dict(source=source > .5, middle=middle > .5, neighbors=neighbors > .5, web=web > .5)
    hits = masks["web"]
    j = int(web.argmax())
    return dict(counts={name: int(mask.sum()) for name, mask in masks.items()},
                middle_only=int((hits & masks["middle"] & ~masks["neighbors"]).sum()),
                neighbors_only=int((hits & masks["neighbors"] & ~masks["middle"]).sum()),
                either=int((hits & masks["neighbors"] & masks["middle"]).sum()),
                neither=int((hits & ~masks["neighbors"] & ~masks["middle"]).sum()),
                suppressed_middle=int((~hits & masks["middle"]).sum()),
                peak=dict(degrees=float(angles[j]), source=float(source[j]), middle=float(middle[j]),
                          neighbors=float(neighbors[j]), web=float(web[j])))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("synchronized", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
    angles = np.arange(720)/2
    results = []
    for i in range(1, len(axes)-1):
        group = slice(i-1, i+2)
        a, b, c = profiles["source"][group]
        x, y, z = profiles["decoded"][group]
        arrays = [curve(lanes, axes[group], angles, prior["settings"])
                  for lanes in ((a,b,c), (a,y,c), (x,b,z), (x,y,z))]
        results.append(dict(center=i, **compare(angles, *arrays)))
    return dict(job=prior["job"], settings=prior["settings"], samples=len(angles), results=results)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
