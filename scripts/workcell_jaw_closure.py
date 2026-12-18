"""Fixed-pose parallel-jaw surface contacts in the complete job 400 scene."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.measure_bin_rim_access import CENTRES_M
from scripts.measure_bin_rim_sweep import clip
from scripts.workcell_stereo import ROOT, scene


def closure(triangles, *, depth=12):
    """World mm relative to the commanded XZ centre. Vertical approach, then X stroke."""
    if not np.isfinite(depth) or depth <= 0:
        raise ValueError("Expected positive finite finger depth")
    supports = []
    for tri in triangles:
        p = tri
        for axis, bound, sign in ((2, -depth/2, 1), (2, depth/2, -1), (1, 766, 1),
                                  (0, -31, 1), (0, 31, -1)):
            p = clip(p, axis, bound, sign)
            if not len(p):
                break
        if not len(p):
            continue
        if np.max(abs(p[:, 0])) >= 28:
            return dict(status="descent_blocked")
        p = clip(p, 1, 796, -1)
        if len(p):
            supports.extend(p[:, 0])
    if not supports or min(supports) >= 0 or max(supports) <= 0:
        return dict(status="missing_opposed_surfaces")
    left, right = min(supports), max(supports)
    return dict(status="opposed", width_mm=round(right-left, 6),
                midpoint_mm=round((left+right)/2, 6),
                first_stroke_mm=round(min(28+left, 28-right), 6),
                independent_contact_gap_ms=round(abs(left+right)*100, 6))


def measure(triangles):
    t = triangles * 1000
    lo, hi = t.min(axis=1), t.max(axis=1)
    rows = {}
    for i, (x, z) in enumerate(CENTRES_M):
        for j in range(9):
            center = np.array([x*1000+(j%3-1)*70, 0, z*1000-(j//3-1)*70])
            keep = ((hi >= center+[-31, 766, -6]).all(axis=1)
                    & (lo[:, 0] <= center[0]+31) & (lo[:, 2] <= center[2]+6))
            rows[f"bushing-{i}-{j}"] = closure(t[keep]-center)
    return rows


def study(export):
    inventory = json.loads((ROOT/"workcell-web-400-cable-distance.json").read_text())
    result = dict(schema="daedalus.jaw_closure.v1", opening_mm=56, speed_per_jaw_mm_s=10,
                  finger_xyz_mm=[3, 30, 12], final_bottom_mm=766)
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        digest = inventory[key]["sha256"]
        result[key] = dict(sha256=digest, contacts=measure(scene(path, digest)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
