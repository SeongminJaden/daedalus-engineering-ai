"""Check zero-yaw bin entry on a position grid anchored at each source centre."""
import argparse
import json
from math import ceil, floor, isfinite
from pathlib import Path


def check(row, pitch_mm, side_mm, error_mm=0.):
    if row["nominal_side_mm"] - (side_mm + 2 * error_mm) > 1e-7:
        return "clear", [0., 0.]
    # Endpoints touch the wall. Only strict interior points can clear.
    axes = [(floor((lo + error_mm) / pitch_mm) + 1, ceil((hi - error_mm) / pitch_mm) - 1)
            for lo, hi in row["necessary_offset_xz_intervals_mm"]]
    if any(lo > hi for lo, hi in axes):
        return "excluded", None
    center = row["offset_xz_mm"]
    margin = row["minimum_linf_clearance_mm"]
    # The grid point nearest the verified centre maximizes this lower bound.
    nearest = [max(lo, min(round(mid / pitch_mm), hi)) * pitch_mm
               for (lo, hi), mid in zip(axes, center)]
    slack = margin - max(abs(x - mid) for x, mid in zip(nearest, center))
    return ("clear", nearest) if slack - error_mm > 1e-7 else ("unresolved", None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pitch_um", type=float)
    parser.add_argument("--error-um", type=float, default=0.,
                        help="Maximum absolute position error on each lateral axis")
    args = parser.parse_args()
    if not isfinite(args.error_um) or args.error_um < 0:
        parser.error("Position error must be finite and nonnegative")
    if not isfinite(args.pitch_um) or args.pitch_um <= 0:
        parser.error("Grid pitch must be finite and positive")
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-bin-recenter.json"
    record = json.loads(path.read_text())
    for variant in ("source", "export"):
        for i, row in enumerate(record[variant]["bins"]):
            status, offset = check(row, args.pitch_um / 1000, record["side_mm"], args.error_um / 1000)
            print(variant, i, status, "offset_mm", offset)
