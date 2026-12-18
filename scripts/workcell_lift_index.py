"""Search indexed starting angles for a rigid bank of lift bars."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.workcell_lift_rotation import ROOT, profiles, scene, support


def indexed(parts, travel=5, *, subdivisions=1):
    """Uniform angular detents. All bars share one fixed lateral adjustment."""
    def hull(arrays):
        points = np.vstack(arrays)
        return points[ConvexHull(points).vertices]

    right, left = hull(parts[:-1]), hull(parts[1:])
    rows = []
    for index in range(360*subdivisions):
        angle = index if subdivisions == 1 else index/subdivisions
        c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
        rot = np.array([[c, s], [-s, c]])
        a = support(right@rot, travel)
        b = support(-left@rot, travel)
        rows.append((50-a-b, angle, (a-b)/2))
    width, angle, shift = max(rows, key=lambda r: r[0])
    return dict(travel_deg=travel, best_start_deg=angle, best_width_mm=round(width, 7),
                lateral_shift_mm=round(shift, 7), passing_starts=sum(w > 9.8 for w, _, _ in rows))


def study(path):
    prior = json.loads((ROOT/"workcell-web-400-lift-bars.json").read_text())
    result = dict(schema="daedalus.lift_index.v1", detent_deg=1, width_mm=9.8)
    for key, file in (("source", ROOT/"complex-workcell-001.glb"), ("export", path)):
        digest = prior[key]["sha256"]
        parts = list(profiles(scene(file, digest)*1000))
        # Any one-degree sweep contains a full aligned half-degree cell.
        bound = indexed(parts, .5, subdivisions=2)
        result[key] = dict(sha256=digest, half_degree_cells=bound, trials=[indexed(parts, deg) for deg in (0, 1, 5, 10)])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
