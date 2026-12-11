"""Depth-only inspection at nominal axle coordinates with axial registration error."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_workcell_pin_depth_map import local_parts
from scripts.measure_roller_visibility import depth_map


REFERENCE_COLUMNS = (6, 7, 8, 9, 38, 39, 40, 41)
THRESHOLD_M = .760


def register_rows(heights, center):
    """Locate the low deck strip on both sides of the pin; abstain on ambiguity."""
    start, end = center - 14, center + 14
    # Four lateral reference columns per side, approximately 8 mm off axis.
    refs = heights[start:end, REFERENCE_COLUMNS]
    if refs.shape != (28, 8) or not np.isfinite(refs).all():
        return None
    low = np.all(refs <= THRESHOLD_M, axis=1)
    indices = np.flatnonzero(low)
    if (not len(indices) or indices[0] == 0 or indices[-1] == len(low)-1
            or not np.all(np.diff(indices) == 1)):
        return None
    return start + int(np.rint((indices[0] + indices[-1] + 1) / 2))


def depth_margins(heights, initial, registered):
    refs = heights[initial-14:initial+14, REFERENCE_COLUMNS]
    # A reference row is low iff the largest of its eight samples is low.
    row_margin = np.min(np.abs(refs.max(axis=1) - THRESHOLD_M))
    roi = heights[registered-2:registered+2, 22:26].ravel()
    # A strict majority of 16 requires the ninth largest (eighth smallest).
    decision_margin = abs(np.sort(roi)[7] - THRESHOLD_M)
    return dict(reference_row_mm=1000 * row_margin, pin_vote_mm=1000 * decision_margin)


def partial_vote(roi):
    """Certify the 4 by 4 vote only when every completion agrees."""
    if roi.shape != (4, 4):
        raise ValueError("Expected a 4 by 4 inspection region")
    finite = np.isfinite(roi)
    high = int(np.count_nonzero(finite & (roi > THRESHOLD_M)))
    low = int(np.count_nonzero(finite)) - high
    if high >= 9:
        return True, high - 9
    if low >= 8:
        return False, low - 8
    return None, None


def inspect(directory, register=False, bounds=False, dropout=False):
    if (bounds or dropout) and not register:
        raise ValueError("Depth bounds and dropout analysis require registration")
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                            / "workcell-web-400-pin-bank-depth.json").read_text())
    result = dict(job=400, pitch_mm=.5, roi_pixels=[4, 4], threshold_world_y_mm=760,
                  criterion="strict majority above threshold", offset_axis="world Z")
    for key, filename in (("source", "workcell.glb"), ("removed_control", "workcell.glb"),
                          ("export", "workcell_glb.low.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != reference["hashes"]["source" if key == "removed_control" else key]:
            raise ValueError("Unexpected workcell GLB")
        scene = trimesh.load_scene(path, process=False)
        witnesses = {}
        dropout_limits = {}
        offsets = range(-8, 9)
        rows = {k: dict(offset_mm=.5*k, false_present=[], false_absent=[]) for k in offsets}
        if register:
            for row in rows.values():
                row["unresolved"] = []
        for site in reference["sites"]:
            target = site["target_m"]
            xz = np.array(target)[[0, 2]]
            parts = local_parts(scene, xz, (.012, .012) if register else (.012, .008))
            if key == "removed_control":
                parts = [(name, mesh) for name, mesh in parts if name != site["pin"]]
            height = 48 if register else 32
            heights, _ = depth_map(parts, target, 1, 1, resolution=(48, height))
            expected = key == "source" or (key == "export" and site["section_trace_at_three_stations"])
            for k in offsets:
                # Rows increase toward negative Z. At zero offset the 4x4
                # footprint straddles the target, centred between four pixels.
                center = height // 2 - k
                if register:
                    center = register_rows(heights, center)
                    if center is None:
                        rows[k]["unresolved"].append(site["pin"])
                        continue
                if bounds:
                    margins = depth_margins(heights, height // 2 - k, center)
                    for name, value in margins.items():
                        if name not in witnesses or value < witnesses[name]["margin_mm"]:
                            witnesses[name] = dict(margin_mm=value, site=site["pin"], offset_mm=.5*k)
                roi = heights[center-2:center+2, 22:26]
                if roi.shape != (4, 4) or not np.isfinite(roi).all():
                    raise ValueError("Inspection region extends beyond valid depth")
                if dropout:
                    vote, budget = partial_vote(roi)
                    if vote != expected:
                        raise ValueError("Baseline disagrees with section control")
                    name = "present" if vote else "absent"
                    if name not in dropout_limits or budget < dropout_limits[name]["missing_pixels"]:
                        dropout_limits[name] = dict(missing_pixels=budget, site=site["pin"], offset_mm=.5*k)
                present = np.count_nonzero(roi > THRESHOLD_M) > roi.size / 2
                if present != expected:
                    rows[k]["false_present" if present else "false_absent"].append(site["pin"])
        result[key] = dict(sha256=digest, sites=len(reference["sites"]), offsets=list(rows.values()))
        if bounds:
            result[key]["minimum_depth_margins"] = witnesses
        if dropout:
            result[key]["roi_dropout_budget"] = dropout_limits
    if register:
        result["registration"] = "midpoint of one bounded low deck band, eight lateral reference columns"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--register", action="store_true", help="Recenter the ROI on the adjacent deck band")
    parser.add_argument("--depth-bounds", action="store_true", help="Include bounded-error margins for registered finite depth samples")
    parser.add_argument("--roi-dropout", action="store_true", help="Bound arbitrary missing target pixels after successful registration")
    args = parser.parse_args()
    print(json.dumps(inspect(args.directory, args.register or args.depth_bounds or args.roi_dropout, args.depth_bounds, args.roi_dropout), indent=2, allow_nan=False))
