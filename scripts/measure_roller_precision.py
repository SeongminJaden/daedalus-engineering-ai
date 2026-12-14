"""Sensitivity of archived roller contact decisions to local XY rounding."""
import json
from pathlib import Path

import numpy as np

from scripts.replay_platen_phases import independent_offsets


def decisions(rows, cases, angles):
    size = cases*angles
    masks = []
    for row in rows:
        bits = np.unpackbits(np.frombuffer(bytes.fromhex(row["majority_bits_hex"]), np.uint8))
        if len(bits) != (size+7)//8*8 or bits[size:].any():
            raise ValueError("Invalid phase mask length or padding")
        masks.append(bits[:size].reshape(cases, angles))
    return np.array(masks, dtype=bool)


def compare(reference, replay, angles):
    cases = reference["cases_per_center"]
    before = decisions(reference["placements"], cases, angles)
    after = decisions(replay["placements"], cases, angles)
    if before.shape != after.shape:
        raise ValueError("Mismatched placement counts")
    return dict(lost=int((before & ~after).sum()), gained=int((after & ~before).sum()),
                changed_cases=int((before.any(axis=2) != after.any(axis=2)).sum()))


def measure(data):
    hulls = json.loads((data / "workcell-web-400-roller-hulls.json").read_text())
    axes = np.array(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    record = json.loads((data / "workcell-web-400-short-replay.json").read_text())
    angles = [entry["degrees"] for entry in record["offset_plan"]["plan"]]
    result = dict(job=record["job"], angles_deg=angles)
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != record[key]["sha256"]:
            raise ValueError("Mismatched mesh digests")
        ref = record[key]["independent_phase_check"]
        cases = []
        for grid in (1, 10, 100):
            units = 1000/grid
            profiles = [np.rint(np.asarray(row)*units)/units for row in hulls[key]["xy_mm"]]
            trial = independent_offsets(profiles, axes, angles, ref["full_load_travel_mm"], ref["offsets_deg"])
            cases.append(dict(grid_um=grid, **compare(ref, trial, len(angles))))
        result[key] = dict(sha256=hulls[key]["sha256"], cases=cases)
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
