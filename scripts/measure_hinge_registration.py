"""Sample axial pivot errors for the nine-ray workcell inspection fixture."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits


def sweep(path):
    # After a +90 degree turn, a +X pivot error d displaces the tip by (+d,-d)
    # in the fixture XY plane, which is mounted in the workcell XZ plane.
    errors = np.arange(-800, 801) * .05
    offsets = np.array([(x, z) for x in (-1, 0, 1) for z in (-1, 0, 1)])
    x = (.345 + (errors[:, None] + offsets[:, 0]) / 1000).ravel()
    z = (-.620 + (-errors[:, None] + offsets[:, 1]) / 1000).ravel()
    parts = []
    for mesh in trimesh.load_scene(path, process=False).dump():
        lo, hi = mesh.bounds
        if hi[0] >= x.min() and lo[0] <= x.max() and hi[2] >= z.min() and lo[2] <= z.max():
            parts.append((mesh.metadata["name"], mesh))
    height, owners = first_hits(parts, 1, 1, x, z)
    target = owners == "bushing-1-4"
    if not np.isfinite(height).all():
        raise ValueError("A ray missed the workcell")
    counts = target.reshape(-1, 9).sum(axis=1)
    if counts[len(errors)//2] != 9:
        raise ValueError("Nominal fixture misses its target")
    result = {}
    for name, sign in (("toward_origin", -1), ("away_from_origin", 1)):
        samples = counts[(sign*errors >= 0)]
        if sign == -1:
            samples = samples[::-1]
        first = int(np.flatnonzero(samples < 9)[0])
        empty = int(np.flatnonzero(samples == 0)[0])
        result[name] = dict(last_initial_all_nine_mm=round(.05*(first-1), 2),
                            first_partial_mm=round(.05*first, 2), target_hits_at_first_partial=int(samples[first]),
                            first_zero_mm=round(.05*empty, 2),
                            regained_all_nine_after_first_loss=bool(np.any(samples[first:] == 9)))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), directions=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cell_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps({name: sweep(args.cell_dir/name) for name in ("workcell.glb", "decoded.glb")}, indent=2))
