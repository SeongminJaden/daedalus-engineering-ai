"""Screen declared-bound APP workcell returns against source-relative fit caps."""
import argparse
import json
import math
from pathlib import Path

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.plan_app_workcell_pair import digest


def screen(bound, max_delta_um):
    if type(max_delta_um) not in (int, float) or not math.isfinite(max_delta_um) or max_delta_um < 0:
        raise ValueError("Finite nonnegative fit error cap required")
    if bound.get("schema") != "daedalus.app_bound_workcell_pair.v1":
        raise ValueError("Expected bound APP pair")
    result = dict(schema="daedalus.app_workcell_fit_screen.v1", max_delta_um=max_delta_um,
                  cases=[], status="review_required", spending_authorized=False,
                  evidence_authenticity_verified=False)
    if bound.get("status") != "declared_bound":
        return result
    comparison = bound.get("comparison")
    if not isinstance(comparison, dict) or comparison.get("schema") != "daedalus.app_workcell_pair_review.v1":
        raise ValueError("Missing paired comparison")
    cases = comparison["cases"]
    if len(cases) != len(PINS) or {c["file"] for c in cases} != set(PINS):
        raise ValueError("Incomplete or duplicate source roster")
    for case in cases:
        name = case["file"]
        if case.get("source_sha256") != PINS[name] or not digest(case.get("output_sha256")):
            raise ValueError("Source or output identity mismatch")
        unresolved = case.get("unresolved_nodes")
        changed = case.get("changed_decisions")
        maximum = case.get("maximum_absolute_delta_um")
        if (not isinstance(unresolved, list) or type(changed) is not int or changed < 0
                or (maximum is not None and (type(maximum) not in (int, float)
                    or not math.isfinite(maximum) or maximum < 0))):
            raise ValueError("Invalid fit measurements")
        reasons = []
        if changed:
            reasons.append("fit_decision_changed")
        if maximum is not None and maximum > max_delta_um:
            reasons.append("fit_error_cap_exceeded")
        status = ("failed" if reasons else "unresolved" if unresolved or maximum is None
                  else "within_sampled_caps")
        result["cases"].append(dict(file=name, source_sha256=PINS[name],
            output_sha256=case["output_sha256"], unresolved_nodes=unresolved,
            changed_decisions=changed, maximum_absolute_delta_um=maximum, reasons=reasons,
            status=status))
    statuses = {c["status"] for c in result["cases"]}
    result["status"] = ("failed" if "failed" in statuses else "unresolved"
                        if "unresolved" in statuses else "within_sampled_caps")
    result["scope"] = ("Each return is screened against its own source at sampled mid-plane "
                       "offsets. No full-depth fit, contact or service authenticity is established.")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bound_review", type=Path, help="Private bound pair review JSON")
    p.add_argument("--max-delta-um", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(screen(json.loads(args.bound_review.read_bytes()), args.max_delta_um),
                     indent=2, allow_nan=False))
