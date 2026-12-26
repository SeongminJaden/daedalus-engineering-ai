"""Screen sampled camera exposure errors against explicit pixel budgets."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path

from scripts.screen_workcell_camera_exposure import CENTERS_S, FPS, TRACKS


def nonnegative(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Expected finite nonnegative pixel value")
    return value


def screen(comparison, centroid_cap_px, spread_error_cap_px):
    centroid_cap_px = nonnegative(centroid_cap_px)
    spread_error_cap_px = nonnegative(spread_error_cap_px)
    if comparison.get("schema") != "daedalus.workcell_exposure_comparison.v1":
        raise ValueError("Unsupported exposure comparison")
    seen, rows = set(), []
    for row in comparison["rows"]:
        key = (row["fps"], row["midpoint_s"], row["node"])
        if key in seen:
            raise ValueError("Duplicate exposure sample")
        seen.add(key)
        if row["status"] == "unresolved":
            rows.append(dict(fps=key[0], midpoint_s=key[1], node=key[2], status="unresolved"))
            continue
        if row["status"] != "sampled":
            raise ValueError("Unknown exposure status")
        centroid = nonnegative(row["centroid_error_px"])
        source = nonnegative(row["source_rms_px"])
        candidate = nonnegative(row["candidate_rms_px"])
        difference = candidate-source
        if not math.isfinite(row["rms_difference_px"]) or not math.isclose(
                difference, row["rms_difference_px"], rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError("Inconsistent spread difference")
        passed = centroid <= centroid_cap_px and abs(difference) <= spread_error_cap_px
        rows.append(dict(fps=key[0], midpoint_s=key[1], node=key[2],
                         centroid_error_px=centroid, spread_error_px=abs(difference),
                         status="within_caps" if passed else "exceeds_caps"))
    expected = {(fps, time, node) for fps in FPS for time in CENTERS_S for node in TRACKS}
    if seen != expected:
        raise ValueError("Exposure roster mismatch")
    counts = dict(Counter(r["status"] for r in rows))
    status = ("failed" if counts.get("exceeds_caps") else "unresolved"
              if counts.get("unresolved") else "within_caps")
    return dict(schema="daedalus.workcell_exposure_error_screen.v1",
                source_sha256=comparison["source_sha256"],
                candidate_sha256=comparison["candidate_sha256"],
                centroid_cap_px=centroid_cap_px, spread_error_cap_px=spread_error_cap_px,
                status=status, counts=counts, rows=rows,
                service_provenance_verified=False,
                scope="Sampled source-center projections and RMS spread differences only. "
                      "No rendered image, visibility or physical sensor qualification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("comparison", type=Path)
    p.add_argument("--centroid-cap-px", type=float, required=True)
    p.add_argument("--spread-error-cap-px", type=float, required=True)
    args = p.parse_args()
    print(json.dumps(screen(json.loads(args.comparison.read_bytes()), args.centroid_cap_px,
                            args.spread_error_cap_px), indent=2, allow_nan=False))
