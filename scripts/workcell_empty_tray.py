"""Inspect the floor below all 36 bushing footprints after virtual unloading."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

import numpy as np

from scripts.bushing_inertia_screen import ROSTER, ROOT
from scripts.workcell_instances import load
from scripts.workcell_label_transfer import sample

RADII = (14, 20, 24)


def stations():
    for tray in range(4):
        for i in range(9):
            yield (f"bin-{tray}", .06 + .27*tray + (i%3-1)*.07, -.62-(i//3-1)*.07)


def inspect(blob):
    scene = load(blob)
    if not ROSTER.issubset(scene.graph.nodes_geometry):
        raise ValueError("Cannot identify all 36 placements")
    points = list(stations())
    theta = 2*np.pi*(np.arange(32)+.5)/32
    directions = np.column_stack((np.cos(theta), np.sin(theta)))
    offsets = np.vstack([r*.001*directions for r in RADII])
    depth, names = sample(scene, points=points, offsets=offsets, omit=ROSTER)
    names = np.array([re.sub(r"_\d+$", "", n) for n in names.flat]).reshape(names.shape)
    labels = np.array([p[0] for p in points])[:, None]
    rows, failures = [], []
    for i, radius in enumerate(RADII):
        cols = slice(i*32, (i+1)*32)
        delta = (depth[:, cols] - .746)*1000
        observed = names[:, cols]
        valid = np.isfinite(delta)
        same = observed == labels
        passed = same & (np.abs(delta) <= .5)
        for station, ray in np.argwhere(~passed):
            x, z = points[station][1:] + offsets[32*i + ray]
            failures.append(dict(tray=points[station][0], station=int(station%9), radius_mm=radius,
                                 ray=int(ray), xz_m=[float(x), float(z)], observed=observed[station,ray],
                                 offset_mm=float(delta[station,ray]) if valid[station,ray] else None))
        rows.append(dict(radius_mm=radius, rays=delta.size, missing=int((~valid).sum()),
                         other_owners=dict(Counter(str(n) for n in observed[valid & ~same])),
                         passed=int(passed.sum()), affected_sites=int((~passed).any(axis=1).sum()),
                         low=int((valid & (delta < -.5)).sum()), high=int((delta > .5).sum()),
                         minimum_mm=float(delta[valid].min()) if valid.any() else None,
                         maximum_mm=float(delta[valid].max()) if valid.any() else None))
    return dict(sha256=sha256(blob).hexdigest(), rings=rows, failures=failures)


def study(path):
    record = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    original = inspect((ROOT/"complex-workcell-001.glb").read_bytes())
    local = inspect((ROOT/"workcell-reuse-001.glb").read_bytes())
    candidate = inspect(path.read_bytes())
    if original["sha256"] != record["source"]["sha256"] or any(r["passed"] != r["rays"] for r in original["rings"]):
        raise ValueError("Invalid floor reference")
    return dict(schema="daedalus.empty_tray.v1", top_y_m=.746, tolerance_mm=.5,
                matches_web_400=candidate["sha256"] == record["export"]["sha256"],
                source=original, local=local, candidate=candidate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(study(parser.parse_args().candidate), indent=2, sort_keys=True, allow_nan=False))
