"""Rank all two-direction requirements and bound unavoidable omitted errors."""
from itertools import combinations
import json

import numpy as np
from scipy.spatial import cKDTree

from scripts.workcell_jaw_grid import ANGLES, AXES, BOUND, TRAVEL, fixtures, lattice, read

PARENT = "fa1363b4b3b6d14235ebfffa12b50adbb7202710eaff0786640a760e22f71d71"
PAIRS = tuple(combinations(range(4), 2))
ERROR = 5


def reachable(jaws, pins, gaps):
    clear = pins[gaps >= ERROR+1]
    if not len(clear):
        raise ValueError("No feasible pin at this origin")
    distances, _ = cKDTree(clear).query(jaws)
    return jaws[distances+2*ERROR <= TRAVEL]


def study():
    prior = json.loads(read("workcell-web-400-jaw-orthogonal.json", PARENT))
    origins = prior["origins_um"]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    counts = {key:np.zeros((len(PAIRS), len(grids)), dtype=int) for key in ("source", "export")}
    failures = {pair:{} for pair in PAIRS}
    omissions = {pair:[] for pair in PAIRS}
    for name, key, target, _, _, normals, room in fixtures():
        for index, (jaws, pins) in enumerate(grids):
            valid = reachable(jaws, pins, np.min(room-pins@normals.T, axis=1))
            residuals = abs(valid@AXES.T-target)+ERROR
            for i, pair in enumerate(PAIRS):
                keep = (residuals[:, pair] <= 100).all(axis=1)
                if not keep.any():
                    if key == "export":
                        failures[pair].setdefault(name, []).append(index)
                    continue
                counts[key][i, index] += 1
                if key == "source":
                    continue
                other = [a for a in range(4) if a not in pair]
                errors = residuals[keep][:, other].max(axis=1)
                best = errors.argmin()
                if errors[best] > 100:
                    omissions[pair].append(dict(name=name, origin_index=index,
                        jaw_um=valid[keep][best].tolist(), minimum_omitted_peak_um=float(errors[best])))
    if any(c[PAIRS.index((0, 2))].tolist() != prior["pair_totals"][k] for k,c in counts.items()):
        raise ValueError("Orthogonal control changed")
    rows = []
    for i, pair in enumerate(PAIRS):
        totals = counts["export"][i]
        rows.append(dict(angles_deg=[ANGLES[a] for a in pair], source_counts=counts["source"][i].tolist(),
                         export_counts=totals.tolist(), worst_count=int(totals.min()),
                         failed_origins_by_site=failures[pair], unavoidable_omissions=len(omissions[pair]),
                         worst_omission=max(omissions[pair], key=lambda r:r["minimum_omitted_peak_um"], default=None)))
    rows.sort(key=lambda r:(-r["worst_count"], -sum(r["export_counts"]), r["angles_deg"]))
    return dict(schema="daedalus.jaw_pairs.v1", parent_sha256=PARENT, origins_um=origins, rows=rows,
                scope="25 common origins, 5 µm pitch and endpoint error, 80 µm travel. Rank by minimum "
                      "coverage then total passes. Minimize the worst omitted error over every feasible "
                      "pair command. Static source pin facets and WEB jaw targets.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
