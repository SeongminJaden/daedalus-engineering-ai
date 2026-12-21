"""Paired midpoint quadrature for the first staggered reference under yaw."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_yaw as yaw

ROOT = yaw.prior.ROOT
PARENT = "914566663e090c837dff7ad60ef59c8fc1dd9215ce5ea3f286107899592ab430"


def grid(center, corners, n):
    u = (np.arange(n) + .5) / n
    return (center + corners[0] + u[:, None, None] * (corners[2] - corners[0])
            + u[None, :, None] * (corners[1] - corners[0]))


def measure(meshes, center, corners, shift_mm):
    parts, rollers, top = yaw.gap.local_window(meshes, center)
    shifted = center + np.array(shift_mm) / 1000
    low, high = shifted + corners.min(axis=0), shifted + corners.max(axis=0)
    local = []
    for name, mesh in parts:
        triangles = mesh.triangles[:, :, [0, 2]]
        keep = ((triangles.min(axis=1) <= high) & (triangles.max(axis=1) >= low)).all(axis=1)
        if keep.any():
            local.append((name, mesh.submesh([keep], append=True, repair=False)))
    rows = []
    for n in (64, 128, 256, 512):
        points = grid(shifted, corners, n)
        depth, owner = yaw.gap.first_hits(local, 1, 1, points[..., 0], points[..., 1])
        if not np.isfinite(depth).all() or not np.isin(owner, ["bench", *(k for k, _ in rollers)]).all():
            raise ValueError("Unexpected reference hit")
        error = (depth - top) * 1000
        rows.append(dict(n=n, roller_hits=int(np.count_nonzero(owner != "bench")),
                         mean_mm=float(error.mean()), median_mm=float(np.median(error))))
    return rows


def study(directory):
    raw = (ROOT / "workcell-pin-yaw-v1.json").read_bytes()
    placement = (ROOT / "workcell-pin-stagger-window-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT or sha256(placement).hexdigest() != json.loads(raw)["parent_sha256"]:
        raise ValueError("Changed yaw inputs")
    sites = np.array(json.loads(placement)["sites_xz_m"])
    label = json.loads((ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    meshes = {key: yaw.prior.backup.load(directory / file, label[key + "_sha256"])
              for key, file in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}
    cases = []
    for row in json.loads(raw)["cases"]:
        witness = row["sites"][0]["witness"]
        if row["asset"] != "source" or witness is None:
            continue
        centers, corners = yaw.transform(sites, row["degrees"])
        shift = witness["shift_mm"]
        samples = {k: measure(m, centers[0], corners, shift) for k, m in meshes.items()}
        cases.append(dict(degrees=row["degrees"], shift_mm=shift, **samples))
    return dict(schema="daedalus.pin_yaw_area.v1", parent_sha256=PARENT, cases=cases,
                scope="First reference at the archived source witness translation on both assets. "
                "Uniform n by n midpoint grids in the rotated square. Heights relative to each deck. "
                "Discrete area estimates only. No optical model or simulated sensor noise.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
