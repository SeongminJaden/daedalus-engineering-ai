"""Pair opposite axial sections at fixed roller side on archived WEB 400."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PARENT = "97ed5a6585f77a12216d6a1c17c433b67734348f4b67cdf384a069125d72efc5"
LIMIT = .1


def classify(shifts):
    if not np.isfinite(shifts).all() or len(shifts) != 5:
        raise ValueError("Incomplete placement series")
    if min(shifts) > LIMIT:
        return "early"
    if max(shifts) < -LIMIT:
        return "late"
    return "reversal" if min(map(abs, shifts)) > LIMIT else "nonpersistent"


def study():
    raw = (ROOT / "workcell-roller-axial-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed axial controls")
    parent = json.loads(raw)
    rows = parent["cases"]
    index = {(r["roller"], r["center_mm"], r["axial_mm"]): r for r in rows}
    if len(index) != len(rows) or any(r["excluded"] for r in rows):
        raise ValueError("Expected complete unique controls")
    inward = parent["offsets_mm"].index(-1.)
    pairs = []
    controls = []
    for roller in sorted({r["roller"] for r in rows}):
        heights = []
        for side in (-4,4):
            heights.append(index[roller, side, 0]["shifts_mm"][inward])
            for distance in (50,100,150,190):
                a,b = [index[roller,side,z]["shifts_mm"] for z in (-distance,distance)]
                heights.extend([a[inward], b[inward]])
                pairs.append(dict(roller=roller, center_mm=side, distance_mm=distance,
                                  negative=classify(a), positive=classify(b),
                                  difference_mm=b[inward]-a[inward]))
        # Best constant export height subtraction for both sides and all stations.
        controls.append(dict(roller=roller, subtract_mm=(max(heights)+min(heights))/2,
                             residual_mm=(max(heights)-min(heights))/2))
    return dict(schema="daedalus.roller_pairs.v1", parent_sha256=PARENT, pairs=pairs,
                controls=controls, scope="WEB 400. Persistence requires exceeding 0.1 mm at "
                "all five lateral choices. Differences are positive-Z minus negative-Z shifts "
                "at 1 mm inward. One fitted height per roller at that displacement is an "
                "in-sample diagnostic across 18 placements. No physical alignment inferred.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
