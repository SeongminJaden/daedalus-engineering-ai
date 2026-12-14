"""Replay the archived three-angle screen at fixed placements and varied W/k."""
from itertools import product
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_phase import at_angles
from scripts.measure_workcell_roller_turn import roller_profiles
from scripts.select_platen_phases import select


def replay(profiles, axes, angles, travel_mm):
    hits, peaks = [], []
    for i in range(1, len(axes)-1):
        centers = (axes[i-1:i+2] - axes[i])*1000
        middle = at_angles(profiles[i-1:i+2], centers, travel_mm, angles)[:, 1]
        peaks.append(float(max(middle)))
        hits.append(np.flatnonzero(middle > .5).tolist())
    return dict(full_load_travel_mm=travel_mm, peak_center_shares=peaks,
                centers_by_angle=[[i for i, steps in enumerate(hits, 1) if j in steps] for j in range(len(angles))],
                missed_centers=[i for i, steps in enumerate(hits, 1) if not steps])


def common_plan(profiles, axes, travels, nominal_rows, offsets=(0.,)):
    """Require a single witness angle per center across the specified spring cases."""
    rows = []
    for row in nominal_rows:
        i = row["center"]
        n = row["full"]["samples"]
        steps = np.asarray(row["majority_steps"], dtype=int)
        centers = (axes[i-1:i+2]-axes[i])*1000
        for travel, offset in product(travels, offsets):
            if not len(steps):
                break
            shares = at_angles(profiles[i-1:i+2], centers, travel, steps * (360./n) + offset)
            steps = steps[shares[:, 1] > .5]
        rows.append(dict(row, majority_steps=steps.tolist()))
    return select(rows)


def phase_offset_check(profiles, axes, angles, travels, offsets):
    """Keep all selected angles fixed and apply one common phase error."""
    rows = []
    for travel in travels:
        for offset in offsets:
            case = replay(profiles, axes, np.asarray(angles)+offset, travel)
            rows.append(dict(full_load_travel_mm=travel, offset_deg=offset,
                             missed_centers=case["missed_centers"],
                             weakest_peak_share=min(case["peak_center_shares"])))
    return rows


def independent_offsets(profiles, axes, angles, travel_mm, offsets):
    """Hold each local roller's phase error fixed across all replay angles."""
    rotated = {}
    for offset in offsets:
        a = np.radians(offset)
        c, s = np.cos(a), np.sin(a)
        rotated[offset] = [points @ [[c, s], [-s, c]] for points in profiles]
    rows = []
    for i in range(1, len(axes)-1):
        centers = (axes[i-1:i+2]-axes[i])*1000
        peaks, events = [], []
        for errors in product(offsets, repeat=3):
            lanes = [rotated[error][j] for j, error in enumerate(errors, i-1)]
            shares = at_angles(lanes, centers, travel_mm, angles)[:, 1]
            events.extend(shares > .5)
            peaks.append((float(max(shares)), errors))
        weakest, witness = min(peaks)
        rows.append(dict(center=i, majority_bits_hex=np.packbits(events, bitorder="big").tobytes().hex(),
                         majority_cases=sum(v > .5 for v, _ in peaks),
                         weakest_peak_share=weakest, offsets_at_weakest_deg=witness))
    return dict(full_load_travel_mm=travel_mm, offsets_deg=offsets, cases_per_center=len(offsets)**3,
                placements=rows)


def measure(directory, data):
    record = json.loads((data / "workcell-web-400-platen-phase.json").read_text())
    plan = select(record["all_triplets"]["decoded"])
    angles = [p["degrees"] for p in plan]
    axes = np.array(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    result = dict(job=record["job"], degrees=angles, width_m=record["width_m"])
    by_asset = {}
    for key, name in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = directory / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != record[key]["sha256"]:
            raise ValueError(f"Digest mismatch for {name}")
        profiles = list(roller_profiles(path, axes, record["width_m"]))
        by_asset[key] = profiles
        cases = [replay(profiles, axes, angles, d) for d in (.4, .5, .6)]
        if key == "decoded" and cases[1]["centers_by_angle"] != [p["centers"] for p in plan]:
            raise ValueError("Nominal replay differs from the archived angle selection")
        result[key] = dict(sha256=digest, cases=cases)
        if key == "decoded":
            # Only rescan placements missed at the larger full-load travel.
            case = cases[-1]
            grid = np.arange(144)*2.5
            hits = {}
            for i in case["missed_centers"]:
                centers = (axes[i-1:i+2]-axes[i])*1000
                shares = at_angles(profiles[i-1:i+2], centers, case["full_load_travel_mm"], grid)
                hits[str(i)] = grid[shares[:, 1] > .5].tolist()
            case["rescan_majority_degrees"] = hits
            result["common_plan"] = common_plan(profiles, axes, (.4, .6), record["all_triplets"]["decoded"])
    common = [item["degrees"] for item in result["common_plan"]]
    for key, profiles in by_asset.items():
        result[key]["common_replay"] = [replay(profiles, axes, common, d) for d in (.4, .5, .6)]
        result[key]["phase_offset_check"] = phase_offset_check(
            profiles, axes, common, (.4, .5, .6), (-.5, .5))
    travels = (.4, .5, .6)
    offsets = (0., -.5, .5)
    selected = common_plan(by_asset["decoded"], axes, travels, record["all_triplets"]["decoded"], offsets)
    angles = [item["degrees"] for item in selected]
    check = dict(plan=selected, travel_mm=travels, offsets_deg=offsets)
    for key, profiles in by_asset.items():
        # Check two additional phase offsets excluded from angle selection.
        checks = phase_offset_check(profiles, axes, angles, travels, (*offsets, -.25, .25))
        check[key] = [dict(full_load_travel_mm=r["full_load_travel_mm"], offset_deg=r["offset_deg"],
                           covered=len(axes)-2-len(r["missed_centers"]),
                           weakest_peak_share=r["weakest_peak_share"]) for r in checks]
        result[key]["independent_phase_check"] = independent_offsets(profiles, axes, angles, .6, offsets)
    result["offset_plan"] = check
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("artifacts/beta/complex-workcell-001"),
                             Path("docs/physical_ai")), indent=2, allow_nan=False))
