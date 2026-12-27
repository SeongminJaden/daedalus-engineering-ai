"""Screen conservative radial fit margins under declared manufacturing bounds."""
import argparse
import json
import math
from pathlib import Path

from scripts import compare_complex_bore_return as bore
from scripts import review_web_high_detail_receipt as web


def bound(nominal_um, pin_radius_um, bore_inward_um, center_error_um):
    errors = (pin_radius_um, bore_inward_um, center_error_um)
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in errors):
        raise ValueError("Expected finite nonnegative radial error bounds")
    if nominal_um is None:
        return dict(status="unresolved", lower_um=None)
    if not math.isfinite(nominal_um):
        raise ValueError("Invalid nominal clearance")
    # Center-to-boundary distance is nominal clearance plus the nominal 9980 µm pin radius.
    if nominal_um + 9980 <= center_error_um:
        return dict(status="unresolved", lower_um=None)
    lower = nominal_um-sum(errors)
    return dict(status="guaranteed_positive" if lower > 0 else "positive_not_guaranteed", lower_um=lower)


def screen(measurement, pin_radius_um, bore_inward_um, center_error_um):
    if measurement.get("schema") != "daedalus.complex_bore_return.v1":
        raise ValueError("Expected fixed-axis bore comparison")
    bound(None, pin_radius_um, bore_inward_um, center_error_um)
    summaries = {}
    for key, field in (("source", "source_um"), ("candidate", "supplied_um")):
        groups = {}
        for row in measurement["rows"]:
            for sample in row["samples"]:
                offset = sample["offset_um"]
                result = bound(sample[field], pin_radius_um, bore_inward_um, center_error_um)
                group = groups.setdefault(offset, dict(guaranteed_positive=0, positive_not_guaranteed=0,
                                                       unresolved=0, worst=None))
                group[result["status"]] += 1
                witness = dict(node=row["node"], heading_deg=sample["heading_deg"], nominal_um=sample[field],
                               lower_um=result["lower_um"])
                if result["lower_um"] is not None and (group["worst"] is None or result["lower_um"] < group["worst"]["lower_um"]):
                    group["worst"] = witness
        summaries[key] = groups
    return dict(schema="daedalus.workcell_pin_tolerance.v1", source_sha256=measurement["source_sha256"],
                candidate_sha256=measurement["candidate_sha256"],
                bounds_um=dict(pin_radius=pin_radius_um, bore_inward=bore_inward_um, center_error=center_error_um),
                unresolved_nodes=measurement["unresolved_nodes"], summaries=summaries,
                scope="Conservative lower bound at sampled mid-plane offsets and headings. "
                      "Errors are radial bounds, with arbitrary center-error direction. No full-depth fit or measured tolerances.")


def control():
    _, candidate = web.control_candidate(True)
    return dict(synthetic=True, measurement=screen(bore.compare(candidate), 1., 1., 1.))


def review(receipt, candidate, errors):
    web.bind(receipt, candidate)
    return dict(synthetic=False, run_id=receipt["run_id"], evidence_authenticity_verified=False,
                measurement=screen(bore.compare(candidate), *errors))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--control", action="store_true")
    g.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURN"))
    p.add_argument("--bounds-um", type=float, nargs=3, metavar=("PIN_RADIUS", "BORE_INWARD", "CENTER"))
    a = p.parse_args()
    if a.control:
        if a.bounds_um is not None:
            p.error("The synthetic control uses fixed bounds")
        result = control()
    else:
        if a.bounds_um is None:
            p.error("WEB review requires explicit bounds")
        r, out = a.web
        if out.stat().st_size > web.MAX_BYTES:
            p.error("Return exceeds size limit")
        result = review(json.loads(r.read_bytes()), out.read_bytes(), a.bounds_um)
    print(json.dumps(result, indent=2, allow_nan=False))
