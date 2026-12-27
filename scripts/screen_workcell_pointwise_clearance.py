"""Bound same-time surface-clearance changes in the motion workcell."""
import argparse
import json
import math
from pathlib import Path

from scripts.screen_workcell_clearance_change import compare


def pointwise(source, candidate, cap_mm):
    """Bound the maximum same-time difference on a linear-motion interval."""
    def finite(x):
        return type(x) in (int, float) and math.isfinite(x) and x >= 0

    if not finite(cap_mm):
        raise ValueError("Finite nonnegative clearance cap required")
    values = [[row[k] for k in ("start_gap_mm", "end_gap_mm", "travel_mm")]
              for row in (source, candidate)]
    if any(not finite(x) for row in values for x in row):
        raise ValueError("Invalid clearance samples")
    (a0, a1, la), (b0, b1, lb) = values
    # Surface distance is 1-Lipschitz in translation. The difference of the
    # two distances has Lipschitz constant at most la + lb on normalized time.
    if abs(a1-a0) > la + 1e-5 or abs(b1-b0) > lb + 1e-5:
        raise ValueError("Inconsistent clearance travel")
    f0, f1 = a0-b0, a1-b1
    lower = max(abs(f0), abs(f1))
    upper = max(lower, (abs(f0+f1) + la + lb)/2 + 1e-6)
    status = "failed" if lower > cap_mm else "within_cap" if upper <= cap_mm else "unresolved"
    return dict(max_change_range_mm=[lower, upper], status=status)


def exceedance_fraction(source, candidate, cap_mm):
    """Bound the fraction of an interval above the absolute change cap."""
    pointwise(source, candidate, cap_mm)  # Validate samples and travel.
    f0 = source["start_gap_mm"] - candidate["start_gap_mm"]
    f1 = source["end_gap_mm"] - candidate["end_gap_mm"]
    speed = source["travel_mm"] + candidate["travel_mm"]

    def intersection(lines):
        lo, hi = 0., 1.
        for intercept, slope in lines:
            if slope > 0:
                lo = max(lo, -intercept / slope)
            elif slope < 0:
                hi = min(hi, -intercept / slope)
            elif intercept <= 0:
                return None
        return (lo, hi) if hi > lo else None

    def length(ranges):
        end = total = 0.
        for lo, hi in sorted(r for r in ranges if r is not None):
            total += max(0., hi - max(lo, end))
            end = max(end, hi)
        return min(1., total)

    # Signed Lipschitz cones give sufficient and necessary conditions for
    # exceeding the cap. Open endpoints have zero duration.
    guaranteed = [intersection([(sign*f0-cap_mm, -speed)]) for sign in (1, -1)]
    guaranteed += [intersection([(sign*f1-speed-cap_mm, speed)]) for sign in (1, -1)]
    possible = [intersection([(sign*f0-cap_mm, speed),
                              (sign*f1+speed-cap_mm, -speed)]) for sign in (1, -1)]
    return [length(guaranteed), length(possible)]


def screen(report, cap_mm):
    if type(cap_mm) not in (int, float) or not math.isfinite(cap_mm) or cap_mm < 0:
        raise ValueError("Finite nonnegative clearance cap required")
    result = dict(schema="daedalus.workcell_pointwise_clearance.v1", cap_mm=cap_mm,
                  source_sha256=report["source_sha256"], supplied_sha256=report["supplied_sha256"],
                  status="unresolved", intervals=[])
    if report["status"] != "bounded":
        return dict(result, reason="surface_bounds_unavailable")

    def index(rows):
        out = {}
        for row in rows:
            key = (row["node"], row["start_s"], row["end_s"])
            if key in out or not 0 <= key[1] < key[2] <= 1:
                raise ValueError("Duplicate or invalid interval")
            out[key] = row
        return out

    a, b = index(report["source"]["intervals"]), index(report["supplied"]["intervals"])
    if not a or a.keys() != b.keys():
        return dict(result, reason="interval_correspondence_unresolved")
    for key in sorted(a):
        row = pointwise(a[key], b[key], cap_mm)
        fractions = exceedance_fraction(a[key], b[key], cap_mm)
        if report["source_sha256"] == report["supplied_sha256"]:
            row.update(max_change_range_mm=[0., 0.], status="within_cap")
            fractions = [0., 0.]
        result["intervals"].append(dict(node=key[0], start_s=key[1], end_s=key[2], **row,
                                        exceedance_fraction_range=fractions,
                                        exceedance_seconds_range=[x*(key[2]-key[1]) for x in fractions]))
    statuses = {r["status"] for r in result["intervals"]}
    result["status"] = "failed" if "failed" in statuses else "unresolved" if "unresolved" in statuses else "within_cap"
    result["scope"] = ("Same-time unsigned surface-distance change under linear root translations. "
                       "Bounds do not certify solid contact, camera visibility or service provenance.")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--control", choices=("identity", "frozen"))
    p.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1)
    p.add_argument("--max-change-mm", type=float, required=True)
    args = p.parse_args()
    if args.candidate:
        if args.candidate.stat().st_size > 256 * 1024 * 1024:
            p.error("Candidate exceeds local size limit")
        blob = args.candidate.read_bytes()
    else:
        from scripts.prepare_complex_workcell_motion import build
        animated, frozen = build()
        blob = animated if args.control == "identity" else frozen
    print(json.dumps(screen(compare(blob, args.subdivisions), args.max_change_mm), indent=2, allow_nan=False))
