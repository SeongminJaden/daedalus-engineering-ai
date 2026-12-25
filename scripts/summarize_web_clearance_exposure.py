"""Bound time spent at or below a clearance screen for translating pins."""
import argparse
import json
import math
from pathlib import Path

from scripts.bound_web_screen_sweep import interval_bound
from scripts.bind_beta_evidence_receipt import sha
from scripts.prepare_complex_workcell_motion import TRACKS

EPS_MM = 1e-5


def interval_exposure(a, b, travel, threshold):
    """Return guaranteed and possible fractions using endpoint distance cones."""
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("Positive finite threshold required")
    interval_bound(a, b, travel)  # Validate the Lipschitz premise.
    if travel == 0:
        return (float(max(a, b) + EPS_MM <= threshold),
                float(min(a, b) - EPS_MM <= threshold))
    clamp = lambda x: max(0., min(1., x))
    # The upper envelope is min(a + L*u, b + L*(1-u)).
    left = clamp((threshold - EPS_MM - a) / travel)
    right = clamp((threshold - EPS_MM - b) / travel)
    guaranteed = min(1., left + right)
    # The lower envelope is max(0, a - L*u, b - L*(1-u)).
    start = clamp((a - threshold - EPS_MM) / travel)
    end = clamp(1 - (b - threshold - EPS_MM) / travel)
    return guaranteed, max(0., end - start)


def summarize(report):
    if report.get("schema") != "daedalus.web_adaptive_clearance.v1" or report.get("status") != "measured":
        raise ValueError("Measured adaptive clearance report required")
    threshold = report["threshold_mm"]
    rows = report["intervals"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Missing intervals")
    if {r["node"] for r in rows} != set(TRACKS):
        raise ValueError("Expected exactly the registered pins")
    pins = []
    for name in TRACKS:
        segments = sorted((r for r in rows if r["node"] == name), key=lambda r: r["start_s"])
        cursor = 0.
        lower = upper = 0.
        previous_gap = None
        for row in segments:
            start, end = row["start_s"], row["end_s"]
            if not all(math.isfinite(x) for x in (start, end)) or start != cursor or not start < end <= 1:
                raise ValueError("Intervals must cover 0–1 s without overlaps or gaps")
            a, b = row["start_gap_mm"], row["end_gap_mm"]
            if previous_gap is not None and abs(previous_gap - a) > EPS_MM:
                raise ValueError("Discontinuous endpoint measurements")
            lo, hi = interval_exposure(a, b, row["travel_mm"], threshold)
            lower += (end - start) * lo
            upper += (end - start) * hi
            cursor, previous_gap = end, b
        if cursor != 1.:
            raise ValueError("Incomplete interval coverage")
        pins.append(dict(node=name, guaranteed_s=lower, possible_s=upper))
    return dict(schema="daedalus.web_clearance_exposure.v1",
                source_sha256=report["source_sha256"], supplied_sha256=report["supplied_sha256"],
                threshold_mm=threshold, pins=pins,
                guaranteed_pin_seconds=sum(p["guaranteed_s"] for p in pins),
                possible_pin_seconds=sum(p["possible_s"] for p in pins),
                scope="Bounds on surface distance exposure for piecewise linear translations. "
                      "Pin-seconds sum overlapping pins; they are not scene elapsed time. "
                      "Contact may be intended and zero distance does not establish penetration.")


def compare(report):
    """Bound the change in proximity time for matched source and returned motion."""
    if report.get("schema") != "daedalus.web_adaptive_clearance_comparison.v1" or report.get("status") != "measured":
        raise ValueError("Measured adaptive comparison required")
    source_hash, output_hash = sha(report.get("source_sha256")), sha(report.get("supplied_sha256"))
    source, supplied = report["source"], report["supplied"]
    if (sha(source.get("source_sha256")) != source_hash or sha(source.get("supplied_sha256")) != source_hash
            or sha(supplied.get("source_sha256")) != source_hash or sha(supplied.get("supplied_sha256")) != output_hash
            or source["threshold_mm"] != supplied["threshold_mm"] or source["max_depth"] != supplied["max_depth"]):
        raise ValueError("Comparison identity or screen mismatch")
    if source_hash == output_hash and source != supplied:
        raise ValueError("Identical assets have inconsistent measurements")
    a, b = summarize(source), summarize(supplied)
    pins = []
    for left, right in zip(a["pins"], b["pins"], strict=True):
        if left["node"] != right["node"]:
            raise ValueError("Pin identity mismatch")
        lo = 0. if source_hash == output_hash else right["guaranteed_s"] - left["possible_s"]
        hi = 0. if source_hash == output_hash else right["possible_s"] - left["guaranteed_s"]
        pins.append(dict(node=left["node"], delta_lower_s=lo, delta_upper_s=hi))
    return dict(schema="daedalus.web_clearance_exposure_change.v1", source_sha256=source_hash,
                supplied_sha256=output_hash, threshold_mm=a["threshold_mm"], pins=pins,
                delta_lower_pin_seconds=sum(p["delta_lower_s"] for p in pins),
                delta_upper_pin_seconds=sum(p["delta_upper_s"] for p in pins),
                scope="Returned minus source proximity time. Bounds are conservative and may overlap zero. "
                      "Pin-seconds are not scene duration or a defect verdict.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    result = compare(report) if report.get("schema") == "daedalus.web_adaptive_clearance_comparison.v1" else summarize(report)
    print(json.dumps(result, indent=2, allow_nan=False))
