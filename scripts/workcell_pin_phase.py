"""Displace the 5 x 5 sampling grid inside fixed 100 micrometre pixels."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.workcell_pin_footprint import ROOT, ROSTER, WIDTHS_UM, bounds, load, offsets, sample

PARENT = "3333f129341cf4e47e1a4cf04ab09961254e3a36d98ff52241c42d6176a77f20"
PHASES = tuple(product((-5, 0, 5), repeat=2))


def grids():
    base = offsets(5).reshape(len(WIDTHS_UM), 4, 25, 2)[WIDTHS_UM.index(100)]
    return np.vstack([base.reshape(-1, 2) + np.array(phase)*1e-6 for phase in PHASES])


def compare(ref, observed):
    a, owner = ref
    b, label = observed
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Incomplete depth samples")
    floors = np.array(["bin-"+k.split("-")[1] for k in sorted(ROSTER)])[:, None, None]
    rims = np.array(sorted(ROSTER))[:, None, None]
    if not np.all((owner == floors) | (owner == rims)):
        raise ValueError("Unregistered reference label")
    up = (owner == floors) & (label == rims)
    down = (owner == rims) & (label == floors)
    changed = (owner != label).any(axis=-1)
    failed = abs(a.mean(axis=-1)-b.mean(axis=-1)) > .0005
    return dict(floor_to_rim=int(up.sum()), rim_to_floor=int(down.sum()),
                other_label_changes=int(((owner != label) & ~(up | down)).sum()),
                failed_pixels=int(failed.sum()), failed_with_same_labels=int((failed & ~changed).sum()),
                flagged_sites=[k for k, flag in zip(sorted(ROSTER), failed.any(axis=1), strict=True) if flag])


def study(candidate):
    raw = (ROOT / "workcell-pin-footprint-400.json").read_bytes()
    parent = json.loads(raw)
    source = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    if (sha256(raw).hexdigest() != PARENT or sha256(shared).hexdigest() != parent["shared"]["sha256"]
            or sha256(source).hexdigest() != json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]["source"]["sha256"]):
        raise ValueError("Changed input archive")
    scene = load(source)
    points = [(k, *bounds(scene, k).mean(axis=0)[[0, 2]]) for k in sorted(ROSTER)]
    def probe(model):
        return tuple(v.reshape(len(points), len(PHASES), 4, 25) for v in sample(model, points=points, offsets=grids()))
    reference = probe(scene)
    result = {}
    for name, blob in (("shared", shared), ("candidate", candidate)):
        views = probe(load(blob))
        digest = sha256(blob).hexdigest()
        rows = []
        for i, phase in enumerate(PHASES):
            record = compare(tuple(x[:, i] for x in reference), tuple(x[:, i] for x in views))
            if phase == (0, 0) and digest == parent[name]["sha256"]:
                original = next(r for r in parent[name]["rows"] if r["method"]=="mean" and r["side"]==5 and r["width_um"]==100)
                if record["failed_pixels"] != original["failed"]:
                    raise ValueError("Centered control changed")
            rows.append(dict(phase_xz_um=list(phase), **record))
        result[name] = dict(sha256=digest, rows=rows)
    return dict(schema="daedalus.workcell_pin_phase.v1", parent_sha256=PARENT, source_sha256=sha256(source).hexdigest(),
                width_um=100, depth_limit_mm=.5, views=result,
                scope="Same subcell shifts on both scenes. Exact first-hit labels and mean depth per pixel.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(study(parser.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
