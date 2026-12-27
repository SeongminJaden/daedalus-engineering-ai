"""Screen changes in interval-minimum surface clearance for the motion workcell."""
import argparse
import json
import math
from pathlib import Path

from scripts.bound_web_workcell_static_sweep import baseline, bound
from scripts.bound_web_screen_sweep import sample_times
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_complex_workcell_motion import build
import hashlib


def compare(blob, subdivisions=1):
    """Align both clips on the union of their keyframe grids before bounding."""
    source, _ = build()
    result = dict(schema="daedalus.workcell_aligned_sweep.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(), status="unresolved")
    try:
        a, b = tracks(source), tracks(blob)
        if any(t is None for t in (*a.values(), *b.values())):
            return dict(result, reason="pin_transform_unresolved")
        ta, tb = sample_times(a, subdivisions), sample_times(b, subdivisions)
        if ta is None or tb is None:
            return dict(result, reason="keyframe_budget")
        times = sorted(set(ta) | set(tb))
        if len(times) > 17:
            return dict(result, reason="aligned_time_budget")
        ref = baseline(subdivisions) if times == ta else bound(source, subdivisions, times)
        actual = bound(blob, subdivisions, times)
        return dict(result, status="bounded" if ref["status"] == actual["status"] == "bounded"
                    else "unresolved", source=ref, supplied=actual)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, reason=str(exc))


def interval_change(source, candidate, cap_mm):
    """Bound the absolute difference between two interval minima."""
    if type(cap_mm) not in (int, float) or not math.isfinite(cap_mm) or cap_mm < 0:
        raise ValueError("Finite nonnegative clearance-change cap required")
    def limits(row):
        lo = row["lower_bound_mm"]
        hi = min(row["start_gap_mm"], row["end_gap_mm"])
        if any(type(x) not in (int, float) or not math.isfinite(x) or x < 0 for x in (lo, hi)) or lo > hi + 1e-9:
            raise ValueError("Invalid clearance bounds")
        return min(lo, hi), hi
    a, b = limits(source), limits(candidate)
    lower = max(0., a[0]-b[1], b[0]-a[1])
    upper = max(abs(a[0]-b[1]), abs(a[1]-b[0]))
    status = "failed" if lower > cap_mm else "within_cap" if upper <= cap_mm else "unresolved"
    return dict(source_range_mm=list(a), candidate_range_mm=list(b),
                absolute_change_range_mm=[lower, upper], status=status)


def screen(report, cap_mm):
    if type(cap_mm) not in (int, float) or not math.isfinite(cap_mm) or cap_mm < 0:
        raise ValueError("Finite nonnegative clearance-change cap required")
    result = dict(schema="daedalus.workcell_clearance_change.v1", cap_mm=cap_mm,
                  source_sha256=report["source_sha256"], supplied_sha256=report["supplied_sha256"],
                  status="unresolved", intervals=[])
    if report["status"] != "bounded":
        return dict(result, reason="surface_bounds_unavailable")
    def index(rows):
        out = {}
        for r in rows:
            key = (r["node"], r["start_s"], r["end_s"])
            if key in out or key[1] >= key[2]:
                raise ValueError("Duplicate or invalid interval")
            out[key] = r
        return out
    a, b = index(report["source"]["intervals"]), index(report["supplied"]["intervals"])
    if not a or a.keys() != b.keys():
        return dict(result, reason="interval_correspondence_unresolved")
    identical = report["source_sha256"] == report["supplied_sha256"]
    for key in sorted(a):
        row = interval_change(a[key], b[key], cap_mm)
        if identical:
            row.update(absolute_change_range_mm=[0., 0.], status="within_cap")
        result["intervals"].append(dict(node=key[0], start_s=key[1], end_s=key[2], **row))
    statuses = {r["status"] for r in result["intervals"]}
    result["status"] = "failed" if "failed" in statuses else "unresolved" if "unresolved" in statuses else "within_cap"
    result["scope"] = ("Bounds differences of interval-minimum unsigned surface distances. "
                       "This is not pointwise trajectory error, solid contact or physical qualification.")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidate", type=Path)
    p.add_argument("--control", choices=("identity", "frozen"))
    p.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1)
    p.add_argument("--max-change-mm", required=True, type=float)
    args = p.parse_args()
    if bool(args.candidate) == bool(args.control):
        p.error("Provide a candidate or a control")
    if args.control:
        from scripts.prepare_complex_workcell_motion import build
        source, frozen = build()
        blob = source if args.control == "identity" else frozen
    else:
        if args.candidate.stat().st_size > 256 * 1024 * 1024:
            p.error("Candidate exceeds local size limit")
        blob = args.candidate.read_bytes()
    print(json.dumps(screen(compare(blob, args.subdivisions), args.max_change_mm),
                     indent=2, allow_nan=False))
