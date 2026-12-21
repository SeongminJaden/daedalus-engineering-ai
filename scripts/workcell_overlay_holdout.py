"""Freeze WEB 400 replacement sites before shifting both command grids."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_jaw_overlay import (
    BOUND, LAYER, ROOT, choose, fixtures, lattice, load, midpoints, read, subset,
)

PARENT = "15c32ec1589d95f3fde051dd7f5516127935bcf1803f7cb4b5abfa81a3255617"
FILE = "workcell-jaw-overlay-14-v1.glb"


def study():
    prior = json.loads(read("workcell-web-400-coupled-pitch.json", PARENT))
    base, = [r for r in prior["rows"] if (r["jaw_pitch_um"], r["pin_pitch_um"]) == (5, 2.5)]
    names = sorted(base["failures"]["export"])
    raw = read("workcell-bushing-collision-v1.glb", LAYER)
    layer = load(raw)
    blob = subset(layer, names)
    overlay = load(blob)
    if sorted(overlay.graph.nodes_geometry) != names:
        raise ValueError("Replacement sites changed")
    origins = np.asarray(prior["origins_um"])+0.25
    grids = [(lattice(BOUND, o), lattice(40, 2*o)/2) for o in origins]
    failures = {k: {} for k in ("export", "overlay", "full")}
    worst = {}
    visited = set()
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        visited.add(name)
        source = midpoints(layer, name)
        if name in names and not np.array_equal(midpoints(overlay, name), source):
            raise ValueError("Replacement supports changed")
        for i, (jaws, pins) in enumerate(grids):
            gaps = (room-pins@normals.T).min(axis=1)
            results = {mode: choose(t, gaps, base["error_um"], jaws=jaws, pins=pins)
                       for mode, t in (("export", target), ("full", source))}
            results["overlay"] = results["full" if name in names else "export"]
            for mode, row in results.items():
                if row["status"] != "pass":
                    failures[mode].setdefault(name, {}).setdefault(row["status"], []).append(i)
            shift = results["overlay"].get("worst_shift_um")
            if shift is not None and shift > worst.get("worst_shift_um", -1):
                worst = dict(site=name, origin_index=i, **results["overlay"])
    if len(visited) != 36 or not visited.issuperset(names):
        raise ValueError("Incomplete fixture coverage")
    return dict(schema="daedalus.overlay_holdout.v1", parent_sha256=PARENT,
                overlay_sha256=sha256(blob).hexdigest(), layer_sha256=LAYER,
                overlay_bytes=len(blob), full_bytes=len(raw), selected=names,
                origins_um=origins.tolist(), failures=failures, largest_shift=worst,
                scope="Held-out grid phases on the same scene. Jaw pitch 5 µm, pin pitch 2.5 µm. "
                "Source bores, independent 14 µm endpoint errors, 80 µm travel."), blob


if __name__ == "__main__":
    report, blob = study()
    (ROOT/FILE).write_bytes(blob)
    print(json.dumps(report, indent=2, allow_nan=False))
