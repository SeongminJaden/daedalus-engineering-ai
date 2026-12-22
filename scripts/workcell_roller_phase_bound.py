"""Bound the continuous phase optimum for the archived WEB 400 depth patches."""
from hashlib import sha256
import heapq
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

from scripts import workcell_roller_phase_fit as prior

PARENT = "40eb5f6877a089b6769764f9906026bb55e1daf8b3c0f98c649b26d2fdc1dc01"
GUARD = 1e-8


def bracket(hull, x, y, tolerance=0.0001):
    planes = ConvexHull(hull).equations
    r = float(np.min(-planes[:, 2] / np.linalg.norm(planes[:, :2], axis=1)))
    radius = float(np.max(np.linalg.norm(hull, axis=1)))
    span = float(np.max(abs(x))) + 2
    # Even the endpoints of any edge crossing the query window must be
    # above the horizontal axis for the upper-chain interpolator.
    tangent = np.sqrt(radius**2 - r**2)
    if r <= span or np.sqrt(r*r - span*span) <= 2*tangent:
        raise ValueError("Upper chain coverage uncertain")
    slope = float(tangent * radius / (r - span))
    queue = []
    best = (float("inf"),)
    count = 0

    def add(a, b):
        nonlocal best, count
        angle = (a+b)/2
        dx, dy, peak = prior.fit.solve(prior.rotated(hull, angle), x, y)
        best = min(best, (peak, angle, dx, dy))
        count += 1
        heapq.heappush(queue, (peak - slope*np.deg2rad((b-a)/2) - GUARD, a, b))

    add(-7.5, 7.5)
    while best[0] + GUARD - queue[0][0] > tolerance and count < 2999:
        _, a, b = heapq.heappop(queue)
        add(a, (a+b)/2)
        add((a+b)/2, b)
    low = max(0., float(queue[0][0]))
    high = best[0] + GUARD
    return dict(lower_mm=low, upper_mm=high, evaluations=count, slope_mm_per_rad=slope,
                angle_deg=best[1], dx_mm=best[2], dy_mm=best[3],
                decision="fail" if low > .1 else "pass" if high <= .1 else "unresolved")


def study(directory):
    raw = (prior.fit.prior.ROOT / "workcell-roller-phase-fit-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed phase archive")
    rows = []
    for old, patch in zip(json.loads(raw)["cases"], prior.fit.patches(directory), strict=True):
        ref, hull, _, x, y, _ = patch
        result = bracket(hull, x, y)
        if ref["roller"] != old["roller"] or old["all_ray_refit"]["peak_mm"] < result["lower_mm"]:
            raise ValueError("Inconsistent grid control")
        rows.append(dict(roller=ref["roller"], suffix_only=ref["suffix_only"], **result))
    return dict(schema="daedalus.roller_phase_bound.v1", parent_sha256=PARENT, cases=rows,
                scope="Offline WEB 400. Numerical bounds on minimum peak error over 21 rays, "
                "±7.5 degrees, ±2 mm X and free Y. Diagnostic fit only.", guard_mm=GUARD)


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
