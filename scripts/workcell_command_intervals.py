"""Cover the archived job 400 visual-axis corrections with discrete inward motions."""
import json
import math

import numpy as np

from scripts.workcell_bore_entry import CONTACT_SHA256, ROOT, ROSTER, load, planes
from scripts.workcell_diagonal_correction import radial_limit, read
from scripts.workcell_shared_command import ERROR_UM, STEP_UM, evaluate

RADIUS = .00998


def cover(intervals):
    """Each selected right endpoint also identifies one disjoint witness interval."""
    chosen = []
    for name, (lo, hi) in sorted(intervals.items(), key=lambda item: (item[1][1], item[0])):
        if lo > hi:
            raise ValueError("Empty command interval")
        if not chosen or chosen[-1][1] < lo:
            chosen.append((name, hi))
    return chosen


def study():
    archive = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    layer = load(read("workcell-bushing-collision-v1.glb", archive["collision_sha256"]))
    mesh = next(iter(layer.geometry.values()))
    _, normals, support = planes(mesh)
    cases = [c for c in archive["cases"] if c["axis"] == "visual"]
    if len(cases) != len(ROSTER) or {c["name"] for c in cases} != ROSTER:
        raise ValueError("Incomplete visual axes")
    intervals = {}
    for c in cases:
        offset = np.asarray(c["offset_xz_m"])
        gap = (min(support - normals @ offset) - RADIUS) * 1e6
        if abs(gap - c["gap_um"]) > 1e-4:
            raise ValueError("Visual axis differs from archive")
        limit = radial_limit(offset, normals, support, RADIUS + ERROR_UM*1e-6)
        lo = 0 if gap > ERROR_UM else math.floor(limit * 1e6 / STEP_UM) + 1
        hi = math.floor(np.linalg.norm(offset) * 1e6 / STEP_UM)
        intervals[c["name"]] = (lo, hi)
    chosen = cover(intervals)
    rows = []
    for c in cases:
        name = c["name"]
        lo, hi = intervals[name]
        selected = min(n for _, n in chosen if lo <= n <= hi)
        def check(n):
            return evaluate(mesh, np.asarray(c["offset_xz_m"]), normals, support, RADIUS, n * STEP_UM)
        prior = check(lo - 1) if lo else None
        first, assigned = check(lo), check(selected)
        if (prior and prior["contact_mm"] is None) or min(first["slack_um"], assigned["slack_um"]) <= 0:
            raise ValueError("Unexpected triangle sweep at command boundary")
        rows.append(dict(name=name, lower_step=lo, upper_step=hi, previous=prior,
                         first=first, assigned=assigned))
    return dict(schema="daedalus.workcell_command_intervals.v1", parent_sha256=CONTACT_SHA256,
                visual_sha256=archive["visual_sha256"], collision_sha256=archive["collision_sha256"],
                step_um=STEP_UM, error_um=ERROR_UM, diameter_mm=RADIUS*2000,
                scope="Offline job 400 axes. Exact inward direction per site. No centre crossing.",
                commands=[dict(step=n, witness=name) for name,n in chosen], rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
