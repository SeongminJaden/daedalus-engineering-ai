"""Shared sampled placement windows across WEB 400 roller sides."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PARENT = "461ba05e787fbd61f6a428889a97b9476b34b5490afa3be47318fa066bfcce73"


def longest(offsets, worst, limit):
    offsets, worst = np.asarray(offsets), np.asarray(worst)
    if (offsets.ndim != 1 or worst.shape != offsets.shape or len(offsets) < 2
            or not np.isfinite([offsets, worst]).all() or not np.isfinite(limit)
            or limit < 0 or np.any(worst < 0) or np.any(np.diff(offsets) <= 0)
            or not np.allclose(np.diff(offsets), offsets[1]-offsets[0])):
        raise ValueError("Invalid offset grid or absolute errors")
    indices = np.flatnonzero(worst <= limit)
    if not len(indices):
        return []
    groups = np.split(indices, np.flatnonzero(np.diff(indices) > 1)+1)
    size = max(map(len, groups))
    return [offsets[g].tolist() for g in groups if len(g) == size]


def study():
    raw = (ROOT / "workcell-roller-placement-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed placement archive")
    parent = json.loads(raw)
    offsets = parent["outward_offsets_mm"]
    cases = parent["cases"]
    values = np.abs([r["shifts_by_pitch_mm"] for r in cases])
    if values.shape != (46, 4, 17) or not np.isfinite(values).all():
        raise ValueError("Incomplete paired measurements")
    rows = []
    for pitch, grid in zip([*parent["pitches_mm"], None],
                           [*values.transpose(1,0,2), values.max(axis=1)], strict=True):
        worst = grid.max(axis=0)
        witnesses = [dict(roller=cases[i]["roller"], center_mm=cases[i]["center_mm"])
                     for i in grid.argmax(axis=0)]
        rows.append(dict(pitch_mm=pitch, peak_mm=worst.tolist(), witnesses=witnesses,
                         windows=[dict(limit_mm=t, longest=longest(offsets,worst,t))
                                  for t in (.075, .09, .1, .11, .125)]))
    return dict(schema="daedalus.roller_window.v1", parent_sha256=PARENT, offsets_mm=offsets,
                cases=rows, scope="WEB 400. Null pitch takes worst error across all sampled "
                "pitches and sites. Equal-length ties retained. Only listed offsets are scored. "
                "Negative offsets move both sides inward. No continuous placement guarantee.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
