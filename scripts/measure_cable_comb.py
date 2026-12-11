"""Rigid seven-blade separator clearance over the interior of job 400's cable run."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.bound_workcell_cable_distance import surface_vertices


def fit(z_extents_mm, centres_mm):
    """Intersect admissible Z shifts for equal-width blades at fixed pitch."""
    extents = np.asarray(z_extents_mm)
    # Cable labels decrease in Z; blade i sits between cables i and i+1.
    low = extents[1:, 1] - centres_mm
    high = extents[:-1, 0] - centres_mm
    lo, hi = float(max(low)), float(min(high))
    if lo >= hi:
        raise ValueError("The nominal pitch cannot place even zero-width blades")
    return dict(max_independent_common_width_mm=float(min(high - low)),
                max_rigid_width_mm=hi - lo, best_rigid_shift_mm=(lo + hi) / 2,
                limiting_low_blade=int(np.argmax(low)), limiting_high_blade=int(np.argmin(high)),
                blade_shift_limits_at_zero_width_mm=np.column_stack((low, high)).tolist())


def pitch_window(extents, width_mm):
    """Closed pitch interval allowing one common translation, including tangency."""
    jackets = np.asarray(extents)
    low = jackets[1:, 1] + width_mm / 2
    high = jackets[:-1, 0] - width_mm / 2
    if np.any(low > high):
        return None
    # First blade centre C must satisfy low[i] + i*p <= C <= high[i] + i*p.
    p_min, p_max = 0., float("inf")
    for i, left in enumerate(low):
        for j, right in enumerate(high):
            if i > j:
                p_max = min(p_max, (right - left) / (i - j))
            elif i < j:
                p_min = max(p_min, (right - left) / (i - j))
    if p_min > p_max:
        return None
    return [float(p_min), float(p_max)]


def inspect(directory):
    evidence = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                           "workcell-web-400-cable-distance.json").read_text())
    centres = 98.5 - 9 * np.arange(7)
    span = [.1, 1.05]
    result = dict(job=400, span_x_m=span, nominal_blade_centres_z_mm=centres.tolist())
    for key, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != evidence[key]["sha256"]:
            raise ValueError(f"Unexpected {key} GLB")
        tracks = {}
        for mesh in trimesh.load_scene(path, process=False).dump():
            name = mesh.metadata.get("name", "")
            if name.startswith("cable-"):
                if name in tracks:
                    raise ValueError(f"Duplicate cable geometry: {name}")
                z = surface_vertices(mesh, span)[:, 2] * 1000
                tracks[name] = [float(z.min()), float(z.max())]
        extents = [tracks[f"cable-{i}"] for i in range(8)]
        result[key] = dict(sha256=digest, cable_z_extents_mm=extents, **fit(extents, centres),
                           pitch_interval_mm_for_2_60_mm_blades=pitch_window(extents, 2.60))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(inspect(parser.parse_args().directory), indent=2, allow_nan=False))
