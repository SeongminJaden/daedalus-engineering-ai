"""Transfer a source-only alert limit from cable gap 1–2 to gap 4–5."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_occlusion import DATA, ROOT, FUSION, projected_crops, verify_open
from scripts.jacket_separator_polygon import CONTROLS

OBSTRUCTION = 4.
ALLOWANCE = 1.


def calibrate(source):
    if not source or not all(np.isfinite(v) and v>OBSTRUCTION+ALLOWANCE for v in source):
        raise ValueError("Expected positive calibrated areas")
    return min(source)-OBSTRUCTION-ALLOWANCE


def summarize(values,limit):
    counts = (values<limit).sum(axis=1)
    blocked = (values-OBSTRUCTION<limit).sum(axis=1)
    return dict(min_px2=float(values.min()),max_px2=float(values.max()),
                clear_alerts=int(counts.sum()),obstructed_alerts=int(blocked.sum()),
                min_alerts_per_pose=int(counts.min()),max_alerts_per_pose=int(blocked.max()),
                clear_alerts_by_pose=counts.tolist(),obstructed_alerts_by_pose=blocked.tolist())


def transfer(path,digest,offsets,z):
    result = []
    for _,uv,values in projected_crops(path,digest,offsets,z,gap_z=.0625):
        verify_open(uv)
        result.append(values)
    return np.stack(result)


def study(candidate=None):
    raw = (DATA/"jacket-separator-fusion-v1.json").read_bytes()
    pose = (DATA/"jacket-separator-position-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=FUSION or sha256(pose).hexdigest()!=CONTROLS[16]:
        raise ValueError("Changed reference")
    base = json.loads(pose)
    offsets = [r["offset_xz_mm"] for r in base["rows"]]
    limits = {}
    for v in json.loads(raw)["views"]:
        if [r["offset_xz_mm"] for r in v["source"]]!=offsets:
            raise ValueError("Unmatched calibration cameras")
        limits[v["camera_z_m"]] = calibrate([r["area_px2"][0] for r in v["source"]])
    path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb" if candidate is None else candidate
    digest = base["candidate_sha256"] if candidate is None else sha256(path.read_bytes()).hexdigest()
    views = []
    for z,limit in limits.items():
        a = transfer(DATA/"complex-workcell-001.glb",base["source_sha256"],offsets,z)
        b = transfer(path,digest,offsets,z)
        views.append(dict(camera_z_m=z,limit_px2=limit,trials=a.size,
                          source=summarize(a,limit),candidate=summarize(b,limit),
                          worst_source_headroom_px2=float(a.min()-OBSTRUCTION-limit),
                          worst_candidate_detection_margin_px2=float(limit-b.max())))
    return dict(schema="daedalus.separator_transfer.v1",calibration_sha256=FUSION,
                position_sha256=CONTROLS[16],comparison="WEB 400" if candidate is None else "local",
                candidate_sha256=digest,obstruction_px2=OBSTRUCTION,allowance_px2=ALLOWANCE,
                offsets_xz_mm=offsets,views=views,
                scope="Freeze each source gap 1–2 minimum less 4 square pixels of occlusion and one of "
                      "allowance. Evaluate gap 4–5 on the same workcell. An alert requires area below the limit.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
