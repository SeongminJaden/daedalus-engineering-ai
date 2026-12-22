"""Paired lateral placement sensitivity of an 8 mm sampled tool on WEB 400."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_edges as edges

PARENT = "01aac6cf694c6661ed812b6a9c28b82f0052c9579f8aca7a2b37ac7d02b0ac75"
DELTAS = np.arange(-1., 1.125, .125)


def shifts(x, source, target, side):
    if side not in (-1, 1) or x.min() > -9 or x.max() < 9:
        raise ValueError("Expected full coverage and signed side")
    result = []
    for delta in DELTAS:
        mask = abs(x-side*(4+delta)) <= 4
        result.append(edges.prior.prior.contact(source[mask], target[mask])["first_touch_shift_mm"])
    return result


def study(directory):
    root = edges.prior.prior.ROOT
    raw = (root / "workcell-roller-edges-v1.json").read_bytes()
    full = (root / "workcell-roller-footprint-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT or sha256(full).hexdigest() != edges.PARENT:
        raise ValueError("Changed placement controls")
    introduced = {(r["roller"], r["center_mm"]) for r in json.loads(raw)["cases"]}
    rows = []
    pitches = [.125, .0625, .03125, .015625]
    grids = [edges.prior.patches(directory, p, extent=9) for p in pitches]
    for old, *patches in zip(json.loads(full)["cases"], *grids, strict=True):
        if any(old["roller"] != p[0] for p in patches):
            raise ValueError("Unexpected roller order")
        for side in (-1,1):
            values = [shifts(offsets[:,0], source, target, side)
                    for _, offsets, source, target in patches]
            j = edges.prior.CENTERS.index(side*4)
            if abs(values[0][8]-old["fine_shifts_mm"][-1][j]) > 1e-8:
                raise ValueError("Changed nominal contact")
            rows.append(dict(roller=old["roller"], center_mm=side*4,
                             introduced=(old["roller"], side*4) in introduced,
                             shifts_by_pitch_mm=values))
    return dict(schema="daedalus.roller_placement.v1", parent_sha256=PARENT,
                outward_offsets_mm=DELTAS.tolist(), pitches_mm=pitches,
                cases=rows, scope="WEB 400 sampled contact on 23 exact-name rollers. "
                "Move both tools equally relative to the roller center. Negative offsets move "
                "inward. Positive shifts indicate earlier export contact. No probability model.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
