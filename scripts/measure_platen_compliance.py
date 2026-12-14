"""Vertical roller springs at the job 400 maximum-drop orientation."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG
from scripts.measure_workcell_roller_turn import roller_profiles


def crown_points(lane):
    """Keep vertices that could outrank the highest vertex at some permitted tilt."""
    x, y = lane[lane[:, 1].argmax()]
    slope_limit = np.tan(np.radians(MAX_PITCH_DEG))
    keep = y - lane[:, 1] <= slope_limit * abs(lane[:, 0] - x) + 1e-10
    return np.unique(lane[keep], axis=0)


def reactions(lanes, travel_mm, *, stiffness_ratios=None):
    """Input XY in mm relative to the load line. Travel is full load / stiffness."""
    if not np.isfinite(travel_mm) or travel_mm <= 0:
        raise ValueError("Expected positive finite spring travel")
    # travel_mm = W/k_ref. Each roller carries k_i times its compression.
    if stiffness_ratios is not None:
        ratios = np.asarray(stiffness_ratios, dtype=float)
        if ratios.shape != (len(lanes),) or not np.isfinite(ratios).all() or (ratios <= 0).any():
            raise ValueError("Expected a positive stiffness ratio per roller")
    limit = np.tan(np.radians(MAX_PITCH_DEG))
    low, high = -limit, limit
    for _ in range(70):
        slope = (low + high) / 2
        # Each roller translates as a unit. Only its highest projected point matters.
        projected = [y - slope*x for x, y in (lane.T for lane in lanes)]
        tops = np.array([p.max() for p in projected])
        if stiffness_ratios is None:
            ordered = np.sort(tops)[::-1]
            height = ((ordered.cumsum() - travel_mm) / np.arange(1, len(tops)+1)).max()
            shares = np.maximum(tops - height, 0.) / travel_mm
        else:
            order = np.argsort(tops)[::-1]
            weights = ratios[order]
            height = (((tops[order]*weights).cumsum() - travel_mm) / weights.cumsum()).max()
            shares = ratios*np.maximum(tops - height, 0.) / travel_mm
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


def third_contact(lanes, initial_pitch_deg):
    """Continue a two-support solution until the third crown touches."""
    if len(lanes) != 3:
        raise ValueError("Expected three roller profiles")
    slope = np.tan(np.radians(initial_pitch_deg))
    x, y = np.array([lane[np.argmax(lane[:, 1] - slope*lane[:, 0])] for lane in lanes]).T
    tops = y - slope*x
    free = int(np.argmin(tops))
    active = np.flatnonzero(tops.max() - tops < 1e-7)
    if len(active) != 2:
        raise ValueError("Expected two initial supports")
    i, j = active
    if x[i] >= 0 or x[j] <= 0:
        raise ValueError("Expected supports bracketing the load")
    shares = np.zeros(3)
    shares[i], shares[j] = x[j]/(x[j]-x[i]), -x[i]/(x[j]-x[i])
    # The free roller can present a different vertex as the platen pitches.
    rate = (shares[j] - shares[i]) / (x[j] - x[i])
    u, v = lanes[free].T
    closing = shares[i] + rate*(u-x[i])
    gaps = tops[i] + slope*u - v
    if not np.any(closing > 0):
        raise ValueError("No closing contact")
    travel = np.min(gaps[closing > 0] / closing[closing > 0])
    end_slope = slope - travel*rate
    height = y[i] - end_slope*x[i] - travel*shares[i]
    # Each vertex gap is affine along this branch. Check both endpoints.
    if travel <= 0 or max(abs(slope), abs(end_slope)) > np.tan(np.radians(MAX_PITCH_DEG)):
        raise ValueError("No positive transition inside pitch limits")
    for lane, share in zip(lanes, shares):
        if (lane[:, 1] - end_slope*lane[:, 0]).max() > height + travel*share + 1e-9:
            raise ValueError("A different crown vertex intervenes")
    return dict(entering_index=free, full_load_travel_mm=float(travel),
                pitch_deg=float(np.degrees(np.arctan(end_slope))))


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
        transition = third_contact(lanes, record[key]["pitch_deg"])
        index = transition.pop("entering_index")
        transition["entering_roller"] = record["rollers"][index]
        # Recenter for sub-micrometre spring travel.
        top = max(lane[:, 1].max() for lane in lanes)
        shifted = [lane - [0., top] for lane in lanes]
        transition["shares_at_99_and_101_percent"] = [
            reactions(shifted, transition["full_load_travel_mm"] * factor)["shares"][index]
            for factor in (.99, 1.01)]
        result[key] = dict(sha256=digest, third_contact=transition,
                           crown_xy_mm=[crown_points(lane).tolist() for lane in lanes],
                           cases=[reactions(lanes, d) for d in (.001, .1, .5, 1.)])
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("artifacts/beta/complex-workcell-001"),
                             Path("docs/physical_ai")), indent=2, allow_nan=False))
