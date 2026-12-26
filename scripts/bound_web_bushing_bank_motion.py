"""Refine moving-pin clearance bounds for the selected multi-bushing scene."""
import json

import numpy as np

from scripts import plan_web_bushing_bank as bank
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.bound_web_screen_sweep import interval_bound
from scripts.bound_web_workcell_static_sweep import rigid_scene

REFINEMENTS = (1, 2, 4, 8)


def audit():
    source, manifest = bank.choose.export.candidate()
    candidate = bank.build(source, 12)
    rigid_scene(candidate)
    fixed, _, motion = scene = geometry(candidate)
    _, _, source_motion = geometry(source)
    if any(not all(np.array_equal(x, y) for x, y in zip(motion[n][1:], source_motion[n][1:], strict=True))
           for n in motion):
        raise ValueError("Pin motion changed")
    keys = sorted({0., 1., *(float(t) for _, ts, _ in motion.values() for t in ts if 0 < t < 1)})
    if len(keys) > 5 or len(fixed) > 600_000:
        raise ValueError("Scene exceeds the registered budget")
    fine = REFINEMENTS[-1]
    times = [a+(b-a)*i/fine for a, b in zip(keys, keys[1:]) for i in range(fine)] + [keys[-1]]
    tree = SurfaceTree(fixed)
    gaps = {}
    for t in times:
        _, pins = at_time(scene, t)
        for name, (_, triangles) in pins.items():
            row = tree.gap(triangles)
            if row["status"] != "measured":
                raise ValueError("Triangle budget exceeded")
            gaps[name, t] = row["gap_mm"]
    rows = []
    for n in REFINEMENTS:
        selected = times[::fine//n]
        bounds = []
        for name, (_, ts, xyz) in motion.items():
            def position(t):
                return np.array([np.interp(t, ts, xyz[:, i]) for i in range(3)])
            for a, b in zip(selected, selected[1:]):
                travel = float(np.linalg.norm(position(b)-position(a))*1000)
                lower = interval_bound(gaps[name, a], gaps[name, b], travel)
                bounds.append(dict(node=name, start_s=a, end_s=b, lower_bound_mm=lower))
        rows.append(dict(subdivisions=n, pose_count=len(selected),
                         minimum_lower_bound_mm=min(x["lower_bound_mm"] for x in bounds),
                         inconclusive_intervals=sum(x["lower_bound_mm"] == 0 for x in bounds)))
    return dict(schema="daedalus.web_bushing_bank_sweep.v1", source_sha256=manifest["glb_sha256"],
                candidate_sha256=bank.choose.export.spacing.digest(candidate),
                minimum_sampled_gap_mm=min(gaps.values()), refinements=rows,
                scope="Conservative surface-distance bounds for the two registered linear pin "
                      "translations against static triangles. No solid containment, other moving "
                      "pairs, physical contact or WEB execution is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
