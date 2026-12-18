"""Paired jaw orientations on the job 400 workcell and job 415 isolated control."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_jaw_closure import CENTRES_M, ROOT, closure, scene


def sweep(triangles, isolated=False):
    t = triangles * 1000
    lo, hi = t.min(axis=1), t.max(axis=1)
    rows = {}
    for i, (x, z) in enumerate(CENTRES_M):
        for j in range(9):
            if isolated and (i, j) != (3, 0):
                continue
            center = np.array([x*1000+(j%3-1)*70, 0, z*1000-(j//3-1)*70])
            # Every rotated sweep lies within radius hypot(31, 12) < 34 mm.
            keep = ((hi >= center+[-34, 766, -34]).all(axis=1)
                    & (lo[:, 0] <= center[0]+34) & (lo[:, 2] <= center[2]+34))
            local = t[keep]-center
            contacts = {}
            for angle in (0, 45, 90, 135):
                c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
                rotated = local @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
                for depth in (6, 12, 24):
                    row = closure(rotated, depth=depth)
                    contacts[f"{angle}deg_{depth}mm"] = row.get("midpoint_mm", row["status"])
            rows[f"bushing-{i}-{j}"] = contacts
    return rows


def study(export, isolated):
    prior = json.loads((ROOT/"workcell-web-400-jaw-closure.json").read_text())
    control = json.loads((ROOT/"bushing-web-415-context.json").read_text())
    result = dict(schema="daedalus.jaw_angles.v1", metric="signed support midpoint in mm or failure",
                  angle="from +X toward +Z", opening_mm=56, thickness_mm=3, height_mm=30,
                  bottom_mm=766, depth_axis="perpendicular to closure in XZ")
    for key, path, digest in (("source", ROOT/"complex-workcell-001.glb", prior["source"]["sha256"]),
                              ("export", export, prior["export"]["sha256"]),
                              ("isolated", isolated, control["isolated"]["sha256"])):
        rows = sweep(scene(path, digest), isolated=key == "isolated")
        if key != "isolated":
            for name, row in rows.items():
                if row["0deg_12mm"] != prior[key]["contacts"][name]["midpoint_mm"]:
                    raise ValueError("Prior jaw measurement mismatch")
        result[key] = dict(sha256=digest, contacts=rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("isolated", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.export, args.isolated), indent=2, sort_keys=True, allow_nan=False))
