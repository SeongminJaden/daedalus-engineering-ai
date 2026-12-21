"""Compare shared-bias acceptance intervals for straight and staggered WEB 400 rays."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_redundancy as prior

PARENT = "832cfd624a4802b326353dd9471dbbd3eedf04e2df87cae912fafcfcb3646219"


def interval(errors):
    """Intersect |error + bias| <= 1 mm across all assets and retained sites."""
    if not np.isfinite(errors).all():
        raise ValueError("Missing deck observation")
    low, high = -1. - errors.min(), 1. - errors.max()
    return [float(low), float(high)] if low <= high else None


def study(directory):
    raw = (prior.ROOT / "workcell-pin-redundancy-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed vote archive")
    parent = json.loads(raw)
    baseline = np.array(parent["sites_xz_m"])
    points = baseline.copy()
    points[:, 1] += [-.06, .06, 0.]
    label = json.loads((prior.ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    tilt = prior.fault.tilt
    src = tilt.vertical.reference(directory / "workcell.glb", label["source_sha256"], points)
    out = tilt.vertical.reference(directory / "workcell_glb.low.glb", label["export_sha256"], points)
    heights = np.stack([src, src, out])
    refs = tilt.inputs()[0]
    rows = []
    for i, case in enumerate(prior.cases("reference-fault", prior.FAULT)):
        if not case["corner_accept"]:
            continue
        measured = refs.copy()
        measured[:, case["indices"]] += case["bias_mm"]
        plane = tilt.calibrate(measured)["plane"]
        row = dict(parent_index=i, failed_layouts=case["failed_layouts"])
        for key, sites, y in (("straight", baseline, np.array(parent["heights_mm"])),
                              ("staggered", points, heights)):
            errors = y - 740 - plane @ tilt.design(sites).T
            row[key] = [interval(np.delete(errors, j, axis=1)) for j in range(3)]
        rows.append(row)
    return dict(schema="daedalus.pin_stagger.v1", parent_sha256=PARENT,
                sites_xz_m=points.tolist(), heights_mm=heights.tolist(), cases=rows,
                scope="Fourth-corner survivors only. Entry j omits site j. Closed intervals in mm "
                "give every common interior offset passing both remaining rays on all assets. "
                "Null means empty. Point rays only. Corners and inspection retain parent errors.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
