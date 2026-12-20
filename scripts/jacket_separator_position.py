"""Separate lateral camera translation from shifts of the inspection-plane crop."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_area import DATA, ROOT, areas, views

CONTROL = "ad53c68b135104f501c17014b5f3fdfb0e7aebe4710b0c0c453092b26ca009a8"
SOURCE = "7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b"
OFFSETS = [(0,0)] + [(d,0) for d in (-8,-4,-1,1,4,8)] + [(0,d) for d in (-8,-4,-1,1,4,8)]


def measure(path,digest,n,offset,controls):
    test = np.ones((16,16),dtype=bool)
    test[::4,::4] = False
    counts = []
    for ref,(key,mask) in zip(controls,views(path,digest,n,offset_mm=offset),strict=True):
        if key != (ref["camera_z_m"],ref["first_cable"]):
            raise ValueError("Mismatched camera or gap")
        values = areas(mask,n)[test]
        counts.append(int((values<ref["limit_px2"]).sum()))
    return counts


def study(candidate=None,n=16):
    raw = (DATA/"jacket-separator-registration-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=CONTROL:
        raise ValueError("Changed calibration")
    ref = json.loads(raw)
    controls = [r for r in ref["rows"] if r["samples_per_axis"]==n]
    if len(controls)!=4:
        raise ValueError("Expected four calibrated views")
    if candidate is None:
        path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        digest = ref["candidate_sha256"]
    else:
        path = candidate
        digest = sha256(path.read_bytes()).hexdigest()
    rows = []
    for offset in OFFSETS:
        source = measure(DATA/"complex-workcell-001.glb",SOURCE,n,offset,controls)
        other = measure(path,digest,n,offset,controls)
        if offset==(0,0):
            for label,counts in (("source",source),("candidate",other)):
                if label=="candidate" and candidate is not None:
                    continue
                if counts != [r[label]["boxes"][0]["alerts"] for r in controls]:
                    raise ValueError("Nominal camera results changed")
        rows.append(dict(offset_xz_mm=offset,source_alerts=source,candidate_alerts=other))
    return dict(schema="daedalus.separator_position.v1",registration_sha256=CONTROL,
                source_sha256=SOURCE,comparison="WEB 400" if candidate is None else "local",
                candidate_sha256=digest,samples_per_axis=n,phases_per_view=240,
                views=[{k:r[k] for k in ("camera_z_m","first_cable","limit_px2")} for r in controls],
                scope="Both cameras translate together. The target-plane crops and thresholds remain fixed. "
                      "Each alert count follows the listed view order. Discrete axis offsets only.",rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    parser.add_argument("--samples",type=int,choices=(16,32),default=16)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate,args.samples),indent=2,allow_nan=False))
