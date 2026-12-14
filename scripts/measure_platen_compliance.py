"""Vertical roller springs at the job 400 maximum-drop orientation."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG
from scripts.measure_workcell_roller_turn import roller_profiles


def reactions(lanes, travel_mm):
    """Input XY in mm relative to the load line. Travel is full load / stiffness."""
    if not np.isfinite(travel_mm) or travel_mm <= 0:
        raise ValueError("Expected positive finite spring travel")
    limit = np.tan(np.radians(MAX_PITCH_DEG))
    low, high = -limit, limit
    for _ in range(70):
        slope = (low + high) / 2
        # Each roller translates as a unit. Only its highest projected point matters.
        projected = [y - slope*x for x, y in (lane.T for lane in lanes)]
        tops = np.array([p.max() for p in projected])
        ordered = np.sort(tops)[::-1]
        height = ((ordered.cumsum() - travel_mm) / np.arange(1, len(tops)+1)).max()
        shares = np.maximum(tops - height, 0.) / travel_mm
        contacts = [lane[p >= top - 1e-10, 0] for lane, p, top in zip(lanes, projected, tops)]
        # At a tied facet the resultant can act anywhere along its span.
        lower = shares @ [x.min() for x in contacts]
        upper = shares @ [x.max() for x in contacts]
        if lower > 1e-9:
            low = slope
        elif upper < -1e-9:
            high = slope
        else:
            if abs(shares.sum() - 1) > 1e-9:
                raise ValueError("Force imbalance")
            if any(abs(x).max() > HALF_LENGTH * 1000 * np.cos(np.radians(MAX_PITCH_DEG))
                   for x, f in zip(contacts, shares) if f > 0):
                raise ValueError("Contact outside guaranteed footprint")
            return dict(full_load_travel_mm=travel_mm, shares=shares.tolist(),
                        pitch_deg=float(np.degrees(np.arctan(slope))))
    raise ValueError("No moment balance within pitch limits")


def measure(directory, data):
    record = json.loads((data / "workcell-web-400-rotated-platen.json").read_text())
    axes = json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"]
    nx, ny = record["normal_xy"]
    rotation = np.array([[ny, nx], [-nx, ny]])
    result = dict(job=record["job"], rollers=record["rollers"], normal_xy=[nx, ny])
    for key, name in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = directory / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record[key]["sha256"]:
            raise ValueError(f"Digest mismatch for {name}")
        profiles = roller_profiles(path, axes, record["contact_width_m"])
        lanes = [(np.array(axes[i])-axes[20])*1000 + profile @ rotation
                 for i, profile in enumerate(profiles) if i in record["rollers"]]
        result[key] = dict(sha256=digest, cases=[reactions(lanes, d) for d in (.001, .1, .5, 1.)])
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("artifacts/beta/complex-workcell-001"),
                             Path("docs/physical_ai")), indent=2, allow_nan=False))
