"""Bound simultaneous pin lift under a declared relative timing uncertainty."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts.audit_web_coordinated_lift import checked
from scripts.audit_web_pin_timing import events
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.audit_web_timewarp_control import warp_second


def bounds(first, second, uncertainty_s):
    if type(uncertainty_s) not in (int, float) or not math.isfinite(uncertainty_s) or not 0 <= uncertainty_s <= 1:
        raise ValueError("Expected relative timing uncertainty in [0, 1] seconds")
    a, b = checked(first), checked(second)
    if a is None or b is None:
        return dict(status="unresolved", minimum=None, maximum=None)
    a, b = ([[float(lo), float(hi)] for lo, hi in group] for group in (a, b))
    # Overlap is continuous piecewise linear in the second track's time shift.
    offsets = {-uncertainty_s, 0., uncertainty_s}
    offsets.update(x-y for p in a for q in b for x in p for y in q if -uncertainty_s <= x-y <= uncertainty_s)
    samples = []
    for offset in sorted(offsets):
        overlap = sum(max(0., min(x[1], y[1]+offset)-max(x[0], y[0]+offset)) for x in a for y in b)
        samples.append((overlap, offset))
    low, high = min(samples), max(samples)
    return dict(status="bounded", minimum=dict(overlap_s=low[0], offset_s=low[1]),
                maximum=dict(overlap_s=high[0], offset_s=high[1]), critical_offsets_s=sorted(offsets))


def summarize(blob, threshold_mm=15., uncertainty_s=.05, required_s=.19):
    if (type(threshold_mm) not in (int, float) or not math.isfinite(threshold_mm) or threshold_mm <= 0
            or type(required_s) not in (int, float) or not math.isfinite(required_s) or not 0 <= required_s <= 1):
        raise ValueError("Invalid lift threshold or required overlap")
    timing = events(blob, threshold_mm/1000)
    intervals = timing["intervals_s"]
    result = bounds(*(intervals[n] for n in TRACKS), uncertainty_s)
    margin = result["minimum"]["overlap_s"]-required_s if result["status"] == "bounded" else None
    return dict(sha256=hashlib.sha256(blob).hexdigest(), intervals_s=intervals, bound=result,
                worst_margin_s=margin, meets_requirement=margin >= 0 if margin is not None else None)


def compare(candidate, threshold_mm=15., uncertainty_s=.05, required_s=.19):
    source, _ = build()
    args = (threshold_mm, uncertainty_s, required_s)
    return dict(schema="daedalus.beta_lift_phase_uncertainty.v1", threshold_mm=threshold_mm,
                uncertainty_s=uncertainty_s, required_overlap_s=required_s,
                source=summarize(source, *args), supplied=summarize(candidate, *args),
                scope="Exact duration bounds for piecewise-linear root lift intervals when only the second "
                      "event clock shifts. Illustrative thresholds and offsets. No contact or safety result.")


def controls():
    source, _ = build()
    return dict(schema="daedalus.beta_lift_phase_controls.v1", service_result=False,
                identity=compare(source), delayed=compare(warp_second(source, .5)),
                advanced=compare(warp_second(source, 2.)))


def review_web(receipt, candidate):
    from scripts.review_workcell_motion_receipt import bind
    if receipt.get("track") != "WEB":
        raise ValueError("WEB motion receipt required")
    bind(receipt, candidate)
    return dict(track="WEB", run_id=receipt["run_id"], settings_sha256=receipt["settings_sha256"],
                provenance_verified=False, measurement=compare(candidate))


def review_app(bundle, receipt, cloud, candidate, as_of):
    from scripts.review_app_motion_return import review
    if len(candidate) > 256*1024*1024:
        raise ValueError("Return exceeds local size limit")
    bound = review(bundle, receipt, cloud, candidate, as_of)
    if bound["status"] != "declared_bound":
        return dict(track="APP", status="review_required", blockers=bound["blockers"], measurement=None)
    return dict(track="APP", status="declared_bound", run_id=bound["motion_review"]["run_id"],
                cloud_receipt_sha256=bound["cloud_receipt_sha256"], provenance_verified=False,
                measurement=compare(candidate))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--web", nargs=2, type=Path)
    p.add_argument("--app", nargs=4, type=Path)
    p.add_argument("--plan-as-of")
    a = p.parse_args()
    if a.web and a.app or a.app and not a.plan_as_of:
        p.error("Choose one track; APP requires --plan-as-of")
    if (a.web or a.app) and (a.web or a.app)[-1].stat().st_size > 256*1024*1024:
        p.error("Return exceeds local size limit")
    if a.web:
        r, s = a.web
        result = review_web(json.loads(r.read_bytes()), s.read_bytes())
    elif a.app:
        b, r, c, s = a.app
        result = review_app(json.loads(b.read_bytes()), json.loads(r.read_bytes()), c.read_bytes(),
                            s.read_bytes(), a.plan_as_of)
    else:
        result = controls()
    print(json.dumps(result, indent=2, allow_nan=False))
