"""Separate command quantization from source bore limits in the 14 µm control."""
import json

import numpy as np
from scipy.optimize import linprog

from scripts.workcell_jaw_grid import STEP, approach, fixtures, lattice, read

PARENT = "6333b999e74e98525c17e4efe2b8011b1a93bdb8dd9e899ae0a64f799660896f"


def capacity(normals, room, points):
    limits = (room-points@normals.T).min(axis=1)-1
    i = limits.argmax()
    return float(limits[i]), points[i]


def study():
    prior = json.loads(read("workcell-web-400-jaw-transfer.json", PARENT))
    baseline, = [r for r in prior["rows"] if r["error_um"] == 14]
    origins = prior["origins_um"]
    grids = [(lattice(20, o), lattice(40, 2*np.array(o))/2) for o in origins]
    radius = STEP/2/np.sqrt(2)
    sites = {}
    for name, key, _, mesh, offset, normals, room in fixtures():
        if key != "source":
            continue
        result = linprog([0, 0, -1], A_ub=np.column_stack([normals, np.ones(len(room))]),
                         b_ub=room, bounds=(None, None))
        if not result.success or np.linalg.norm(result.x[:2])+radius > 20:
            raise ValueError("Nearest fine node may exceed command radius")
        if not np.allclose(np.linalg.norm(normals, axis=1), 1, rtol=0, atol=1e-10):
            raise ValueError("Expected unit facet normals")
        best = float(min(room-normals@result.x[:2])-1)
        coarse = [capacity(normals, room, c)[0] for c, _ in grids]
        fine = [capacity(normals, room, f) for _, f in grids]
        failed = [i for i, limit in enumerate(coarse) if limit < 14]
        if failed != baseline["failures"]["full"].get(name, {}).get("no_pin", []):
            raise ValueError("Prior pin failure indices changed")
        idx = int(np.argmin([v for v, _ in fine]))
        limit, point = fine[idx]
        direction = normals[np.argmin(room-normals@point)]
        if limit < 14 or approach(mesh, (offset+point+14*direction)*1e-6) is not None:
            raise ValueError("Worst sampled fine command lacks a clear approach")
        sites[name] = dict(continuous_um=best, center_um=result.x[:2].tolist(),
                           fine_all_phase_lower_um=best-radius, coarse_failed=failed,
                           coarse_um=coarse, fine_um=[v for v, _ in fine],
                           witness_origin_index=idx, command_um=point.tolist(),
                           error_um=(14*direction).tolist())
    return dict(schema="daedalus.pin_resolution.v1", parent_sha256=PARENT,
                origins_um=origins, sites=sites, coarse_pitch_um=STEP, fine_pitch_um=STEP/2,
                scope="Source pin only. Capacities retain 1 µm clearance. One triangle sweep per site.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
