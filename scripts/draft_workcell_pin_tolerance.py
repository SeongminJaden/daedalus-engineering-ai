"""Prepare a local WEB fit-margin draft from a receipt-bound tolerance screen."""
import argparse
import json
from pathlib import Path

from scripts import compare_complex_bore_return as bore
from scripts import review_web_high_detail_receipt as web
from scripts import screen_workcell_pin_tolerance as tolerance


def witness(measurement, bounds):
    if measurement.get("schema") != "daedalus.complex_bore_return.v1":
        raise ValueError("Expected fixed-axis comparison")
    found = []
    for row in measurement["rows"]:
        for sample in row["samples"]:
            a = tolerance.bound(sample["source_um"], *bounds)
            b = tolerance.bound(sample["supplied_um"], *bounds)
            if a["status"] == "guaranteed_positive" and b["status"] == "positive_not_guaranteed":
                found.append(dict(node=row["node"], offset_um=sample["offset_um"],
                                  heading_deg=sample["heading_deg"], source_lower_um=a["lower_um"],
                                  candidate_lower_um=b["lower_um"], source_nominal_um=sample["source_um"],
                                  candidate_nominal_um=sample["supplied_um"]))
    return min(found, key=lambda w: (w["node"], w["offset_um"], w["heading_deg"])) if found else None


def draft(receipt, candidate, bounds):
    source = web.bind(receipt, candidate)
    measurement = bore.compare(candidate)
    if (measurement["source_sha256"] != web.sha(source)
            or measurement["candidate_sha256"] != web.sha(candidate)):
        raise ValueError("Changed bore evidence")
    w = witness(measurement, bounds)
    if w is None:
        return None
    lines = ["# WEB workcell — local tolerance-margin review", "",
             f"Declared run: {receipt['run_id']}", f"Build: {receipt['build']}",
             f"Settings SHA-256: {receipt['settings_sha256']}",
             f"Source SHA-256: {measurement['source_sha256']}",
             f"Return SHA-256: {measurement['candidate_sha256']}", "",
             f"At {w['node']}, offset {w['offset_um']} µm and heading {w['heading_deg']}°, "
             f"the conservative radial margin changes from {w['source_lower_um']:.6f} to "
             f"{w['candidate_lower_um']:.6f} µm under declared bounds {list(bounds)} µm "
             "(pin radius growth, inward bore displacement, center error).", "",
             "Verify the actual receipt and repeat the fixed-axis section check. These assumed "
             "bounds do not establish measured manufacturing errors or actual interference. "
             "Confirm the geometry and check existing reports before submitting."]
    return dict(schema="daedalus.web_pin_tolerance_draft.v1", status="local_draft", witness=w,
                bounds_um=list(bounds), markdown="\n".join(lines)+"\n", submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("returned", type=Path)
    p.add_argument("--bounds-um", type=float, nargs=3, required=True)
    a = p.parse_args()
    if a.returned.stat().st_size > web.MAX_BYTES:
        p.error("Return exceeds size limit")
    print(json.dumps(draft(json.loads(a.receipt.read_bytes()), a.returned.read_bytes(), a.bounds_um),
                     indent=2, allow_nan=False))
