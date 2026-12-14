"""Reproduce job 400 independent phase counts from public planar support hulls."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.measure_workcell_roller_turn import roller_profiles
from scripts.replay_platen_phases import independent_offsets


def hull_profiles(profiles):
    return [points[ConvexHull(points).vertices].tolist() for points in profiles]


def extract(directory, axes, record):
    hulls = {}
    for key, filename in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record[key]["sha256"]:
            raise ValueError(f"Digest mismatch for {filename}")
        profiles = roller_profiles(path, axes, record["width_m"])
        hulls[key] = dict(sha256=digest, xy_mm=hull_profiles(profiles))
    return hulls


def check_placement(actual, prior, key):
    if (actual["center"] != prior["center"] or actual["majority_cases"] != prior["majority_cases"]
            or actual["majority_bits_hex"] != prior["majority_bits_hex"]
            or abs(actual["weakest_peak_share"] - prior["weakest_peak_share"]) > 1e-9):
        raise ValueError(f"Replay mismatch for {key} at {prior['center']}")


def verify(hulls, axes, record):
    angles = [entry["degrees"] for entry in record["offset_plan"]["plan"]]
    for key in ("source", "decoded"):
        expected = record[key]["independent_phase_check"]
        profiles = [np.asarray(row) for row in hulls[key]["xy_mm"]]
        if (len(profiles) != len(axes) or hulls[key]["sha256"] != record[key]["sha256"]
                or any(p.ndim != 2 or p.shape[1] != 2 or len(p) < 3 or not np.isfinite(p).all()
                       for p in profiles)):
            raise ValueError(f"Wrong profile set for {key}")
        replay = independent_offsets(profiles, axes, angles, expected["full_load_travel_mm"],
                                     expected["offsets_deg"])
        count = 0
        for actual, prior in zip(replay["placements"], expected["placements"], strict=True):
            check_placement(actual, prior, key)
            count += actual["majority_cases"]
        print(key, count, "of", len(replay["placements"])*replay["cases_per_center"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract", type=Path, help="Regenerate from the archived GLB directory")
    args = parser.parse_args()
    data = Path("docs/physical_ai")
    record = json.loads((data / "workcell-web-400-short-replay.json").read_text())
    axes = np.asarray(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    path = data / "workcell-web-400-roller-hulls.json"
    hulls = extract(args.extract, axes, record) if args.extract else json.loads(path.read_text())
    verify(hulls, axes, record)
    if args.extract:
        path.write_text(json.dumps(hulls, allow_nan=False, separators=(",", ":"))+"\n")
