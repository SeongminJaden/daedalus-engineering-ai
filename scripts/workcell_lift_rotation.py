"""Continuous lateral clearance during a synchronized conveyor start or reversal."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_lift_bars import ROOT, bank, profiles, scene


def support(points, degrees):
    """Largest X projection from zero through a signed rotation around +Z."""
    if not np.isfinite(degrees) or abs(degrees) > 360:
        raise ValueError("Expected at most one revolution")
    theta = np.deg2rad(degrees)
    x, y = points.T
    edge = np.maximum(x, x*np.cos(theta)-y*np.sin(theta))
    phase = np.mod(-np.sign(theta)*np.arctan2(y, x), 2*np.pi)
    if degrees == 0:
        return float(x.max())
    return float(np.where(phase <= abs(theta), np.hypot(x, y), edge).max())


def interval(points, degrees):
    return -support(-points, degrees), support(points, degrees)


def study(export, isolated):
    prior = json.loads((ROOT/"workcell-web-400-lift-bars.json").read_text())
    control = json.loads((ROOT/"roller-web-405-turn.json").read_text())
    out = dict(schema="daedalus.lift_rotation.v1", width_mm=9.8, axis="+Z",
               description="Angle from parked pose while lift bars span the roller midplane.")
    for key, path, digest in (("source", ROOT/"complex-workcell-001.glb", prior["source"]["sha256"]),
                              ("export", export, prior["export"]["sha256"]),
                              ("isolated", isolated, control["sha256"]["export"])):
        t = scene(path, digest)*1000
        parts = list(profiles(t, 1, 12) if key == "isolated" else profiles(t))
        rows = []
        for deg in (0, 5, -5, 15, -15, 30, -30, 90, -90, 360):
            limits = np.array([(*interval(p, deg), np.hypot(*p.T).max()) for p in parts])
            row = dict(rotation_deg=deg, roller_12_x_bounds_mm=limits[0 if key == "isolated" else 12, :2].round(7).tolist())
            if key != "isolated":
                result = bank(limits)["parked"]
                if deg in (0, 360) and result != prior[key]["parked" if deg == 0 else "all_phases"]:
                    raise ValueError("Parked or full-turn regression")
                row.update(max_common_width_mm=result["max_common_width_mm"],
                           blocked_positions=sum(v <= 0 for v in result["signed_margin_mm"]))
            rows.append(row)
        out[key] = dict(sha256=digest, sweeps=rows)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    parser.add_argument("isolated", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.export, args.isolated), indent=2, sort_keys=True, allow_nan=False))
