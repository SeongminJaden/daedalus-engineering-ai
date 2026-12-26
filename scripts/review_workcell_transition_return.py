"""Compare bounded clearance-transition times for a declared workcell return."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.bracket_workcell_clearance_transition import compare as transitions
from scripts.prepare_complex_workcell_motion import build
from scripts.review_workcell_motion_receipt import bind


def interval(row):
    if row["status"] != "bracketed_first_below":
        return None
    return sorted([row["safe_prefix_end_s"], row["witness_time_s"]])


def compare_rows(reference, supplied, tolerance_s=.005):
    if not np.isfinite(tolerance_s) or tolerance_s <= 0:
        raise ValueError("Positive finite timing tolerance required")
    def index(rows):
        result = {}
        for row in rows:
            key = (row["node"], row["obstacle"], tuple(row["directed_window_s"]))
            if key in result:
                raise ValueError("Duplicate transition identity")
            result[key] = row
        return result
    a, b = index(reference), index(supplied)
    if not a or a.keys() != b.keys():
        raise ValueError("Transition roster mismatch")
    result = []
    for key in a:
        src, dst = a[key], b[key]
        x, y = interval(src), interval(dst)
        delta = None
        if x is None or y is None:
            status = "unresolved"
            if x is not None and dst["status"] in ("already_below", "clear_entire_window"):
                status = "event_outside_window_or_missing"
        else:
            # Difference in chronological seconds, independent of search direction.
            delta = [y[0]-x[1], y[1]-x[0]]
            if delta[1] < -tolerance_s:
                status = "earlier"
            elif delta[0] > tolerance_s:
                status = "later"
            elif max(abs(v) for v in delta) <= tolerance_s:
                status = "within_tolerance"
            else:
                status = "uncertain_at_tolerance"
        result.append(dict(node=key[0], obstacle=key[1], directed_window_s=list(key[2]),
                           source_status=src["status"], candidate_status=dst["status"],
                           source_interval_s=x, candidate_interval_s=y, delta_interval_s=delta,
                           status=status))
    return result


def compare(candidate, receipt=None, tolerance_s=.005):
    source, _ = build()
    if receipt is not None:
        bind(receipt, candidate)
    a, b = transitions(source), transitions(candidate)
    return dict(schema="daedalus.workcell_transition_return.v1",
                source_motion_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                track=receipt["track"] if receipt else None,
                run_id=receipt["run_id"] if receipt else None,
                tolerance_s=tolerance_s, rows=compare_rows(a["rows"], b["rows"], tolerance_s),
                service_provenance_verified=False,
                app_cloud_review_required=bool(receipt and receipt["track"]=="APP"),
                scope="Source geometry with supplied translation tracks. Time intervals bound "
                      "selected unsigned surface-gap threshold crossings. No returned mesh, "
                      "contact, service or cloud provenance is authenticated.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--tolerance-s", type=float, default=.005)
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if args.receipt:
        result = compare(args.candidate.read_bytes(), json.loads(args.receipt.read_bytes()), args.tolerance_s)
    else:
        source, frozen = build()
        result = dict(identical=compare(source, tolerance_s=args.tolerance_s),
                      frozen=compare(frozen, tolerance_s=args.tolerance_s))
    print(json.dumps(result, indent=2, allow_nan=False))
