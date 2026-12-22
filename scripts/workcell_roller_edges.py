"""Attribute changes in sampled roller contact to the two footprint maxima."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_footprint as prior

PARENT = "b826e844c749c51c969221d53761b12e88d72d3a9940efe78e29df18b4c4f4ad"


def peaks(x, heights, center):
    radius = abs(x-center)
    def peak(mask):
        if not mask.any() or not np.isfinite(heights[mask]).all():
            raise ValueError("Missing peak data")
        h = heights[mask].max()
        return float(h), np.unique(x[mask & (abs(heights-h) <= 1e-8)]).tolist()
    narrow, old = peak(radius <= 2)
    wide, new = peak(radius <= 4)
    interior, _ = peak(radius < 4)
    return dict(narrow_x_mm=old, wide_x_mm=new, gain_mm=wide-narrow,
                edge_advantage_mm=wide-interior)


def study(directory):
    raw = (prior.prior.ROOT / "workcell-roller-footprint-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed footprint archive")
    parent = json.loads(raw)
    counts = {}
    rows = []
    for old, patch in zip(parent["cases"], prior.patches(directory, parent["fine_pitch_mm"]), strict=True):
        i, offsets, a, b = patch
        x = offsets[:,0]
        if i != old["roller"]:
            raise ValueError("Changed patch order")
        for j, center in enumerate(parent["centers_mm"]):
            s, t = (peaks(x, h, center) for h in (a,b))
            narrow, wide = [old["fine_shifts_mm"][k][j] for k in (-2,-1)]
            interior = wide + s["edge_advantage_mm"] - t["edge_advantage_mm"]
            if abs(narrow + t["gain_mm"] - s["gain_mm"] - wide) > 1e-8:
                raise ValueError("Shift decomposition failed")
            introduced = abs(narrow) <= .1 < abs(wide)
            key = ("both" if s["edge_advantage_mm"] > 1e-8 and t["edge_advantage_mm"] > 1e-8
                   else "source" if s["edge_advantage_mm"] > 1e-8
                   else "export" if t["edge_advantage_mm"] > 1e-8 else "neither")
            group = counts.setdefault(key, dict(total=0, introduced=0))
            group["total"] += 1
            if introduced:
                group["introduced"] += 1
                rows.append(dict(roller=i, center_mm=center, source=s, export=t, edge=key,
                                 narrow_mm=narrow, wide_mm=wide, without_edges_mm=interior))
    return dict(schema="daedalus.roller_edges.v1", parent_sha256=PARENT, counts=counts, cases=rows,
                scope="WEB 400. Widen from 4 to 8 mm at 0.125 mm pitch. Edge means an outer "
                "column beats all interior heights by over 1e-8 mm. Remove both outer columns "
                "from both surfaces as a sensitivity check. Sampled geometry only.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
