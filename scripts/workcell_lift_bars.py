"""Clearance for a rigid bank of vertical lift bars between conveyor rollers."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.measure_bin_rim_sweep import clip
from scripts.workcell_stereo import ROOT, scene


def profiles(triangles, count=24, start=0):
    """World mm. Clip to the lift span and continuous vertical sweep."""
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    bounds = [(2, -350, 1), (2, -50, -1), (1, 750, 1), (1, 810, -1)]
    keep = np.ones(len(lo), dtype=bool)
    for axis, value, sign in bounds:
        keep &= hi[:, axis] >= value if sign == 1 else lo[:, axis] <= value
    for index in range(start, start+count):
        x = index*50
        polygons = []
        for p in triangles[keep & (hi[:, 0] >= x-25) & (lo[:, 0] <= x+25)]:
            for axis, value, sign in bounds + [(0, x-25, 1), (0, x+25, -1)]:
                p = clip(p, axis, value, sign)
                if not len(p):
                    break
            if len(p):
                polygons.append(p)
        if not polygons:
            raise ValueError("Missing roller surface")
        offsets = np.vstack(polygons)[:, :2]-[x, 780]
        radius = np.linalg.norm(offsets, axis=1).max()
        if radius >= 25:
            raise ValueError("Ambiguous attribution outside roller envelope")
        yield offsets


def envelope(triangles, count=24):
    return np.array([(p[:, 0].min(), p[:, 0].max(), np.linalg.norm(p, axis=1).max())
                     for p in profiles(triangles, count)])


def bank(limits, width=9.8):
    left, right, radius = limits.T
    cases = {}
    for key, a, b in (("parked", right[:-1], left[1:]),
                      ("all_phases", radius[:-1], -radius[1:])):
        low = a + width/2-25
        high = b + 25-width/2
        cases[key] = dict(signed_margin_mm=np.minimum(-low, high).round(6).tolist(),
                          feasible_offset_bounds_mm=[round(float(low.max()), 6), round(float(high.min()), 6)],
                          max_centered_width_mm=round(float(width+2*min(-low.max(), high.min())), 6),
                          max_common_width_mm=round(float(width+high.min()-low.max()), 6))
    return cases


def study(export):
    prior = json.loads((ROOT/"workcell-web-400-jaw-closure.json").read_text())
    out = dict(schema="daedalus.lift_bars.v1", width_mm=9.8, z_mm=[-350,-50], swept_y_mm=[750,810],
               pitch_mm=50, first_center_mm=25, roller_axis_y_mm=780)
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        digest = prior[key]["sha256"]
        limits = envelope(scene(path, digest)*1000)
        out[key] = dict(sha256=digest, min_x_max_x_radius_mm=limits.round(7).tolist(), **bank(limits))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
