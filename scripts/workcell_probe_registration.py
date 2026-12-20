"""Local registration sensitivity at two prespecified inspection sites."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.workcell_orientation_rotation import (
    ROOT, SOURCE, EXPORT, SPANS, ROTATIONS, bushings, load, sweep,
)

REFERENCE = "8f2f67fb850420785c81e199794212212316953c4b4ab23a68ae2175d3c84e0d"
GRID_UM = (-200, -100, 0, 100, 200)


def sample(original, candidate, site):
    center = original.bounds.mean(axis=0)[[0, 2]]
    return np.stack([sweep(candidate, center + np.array([x, z])*1e-6)[site]
                     for x, z in product(GRID_UM, repeat=2)])


def summarize(angles):
    if angles.shape != (len(GRID_UM)**2, len(SPANS), len(ROTATIONS)) or not np.isfinite(angles).all():
        raise ValueError("Incomplete registration grid")
    flags = angles > 5
    i, j, k = np.unravel_index(angles.argmin(), angles.shape)
    positions = list(product(GRID_UM, repeat=2))
    return dict(min_deg=float(angles.min()), max_deg=float(angles.max()),
                minimum_at=dict(xz_um=positions[i], span_mm=SPANS[j], rotation_deg=ROTATIONS[k]),
                above_by_offset=flags.sum(axis=(1, 2)).tolist(),
                above_by_span=flags.sum(axis=(0, 2)).tolist(),
                above_all_offsets_by_span=flags.all(axis=0).sum(axis=1).tolist(),
                minimum_by_span_deg=angles.min(axis=(0, 2)).tolist())


def study(path):
    original = ROOT / "complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest() != SOURCE or sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected archived WEB 400 pair")
    ref = load("workcell-orientation-rotation-v1.json", REFERENCE)
    strong = ref["persistent_sites"][0]
    depth, = [r for r in ref["depth_only_at_1_mm"] if r["reference"] == "1111"]
    source, export = bushings(original), bushings(path)
    sites = []
    for row in (strong, depth):
        name, j = row["name"], row["site"]
        part = source[name]
        control = sample(part, part, j)
        values = sample(part, export[name], j)
        zero = values[list(product(GRID_UM, repeat=2)).index((0, 0))]
        baseline = zero.min() if row is strong else zero.min(axis=1)
        if control.max() > 1e-6 or not np.allclose(baseline, row["min_deg"], rtol=0, atol=1e-6):
            raise ValueError("Reference or source drift")
        sites.append(dict(name=name, site=j, source_max_deg=float(control.max()), **summarize(values)))
    return dict(schema="daedalus.probe_registration.v1", source_sha256=SOURCE, export_sha256=EXPORT,
                rotation_sha256=REFERENCE, offsets_xz_um=list(product(GRID_UM, repeat=2)),
                spans_mm=SPANS, rotations_deg=ROTATIONS, threshold_deg_exclusive=5, sites=sites)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
