"""Measure rigid APP registration sensitivity to individual anchor omissions."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_app_rigid_registration import fit, transform
from scripts.compare_app_landmark_registration import compare

FIXTURE = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-landmarks-synthetic-v1.json"


def audit(raw):
    validated = compare(raw)
    doc = json.loads(raw)
    rows = doc["landmarks"]
    anchors = np.array([r["split"] == "anchor" for r in rows])
    if not 4 <= anchors.sum() <= 64:
        raise ValueError("Expected 4–64 anchors for bounded omission analysis")
    observed = np.array([r["observed"] for r in rows], float)
    reference = np.array([r["reference"] for r in rows], float)
    full = fit(observed[anchors], reference[anchors])
    baseline = transform(observed[~anchors], full)
    results = []
    for i in np.flatnonzero(anchors):
        keep = anchors.copy()
        keep[i] = False
        row = dict(omitted_id=rows[i]["id"])
        try:
            model = fit(observed[keep], reference[keep])
            predicted = transform(observed[~anchors], model)
            displacement = np.linalg.norm(predicted - baseline, axis=1) * 1000
            error = np.linalg.norm(predicted - reference[~anchors], axis=1) * 1000
            row.update(status="evaluated", heldout_max_shift_mm=float(displacement.max()),
                       heldout_max_error_mm=float(error.max()),
                       omitted_error_mm=float(np.linalg.norm(transform(observed[i], model)-reference[i])*1000))
        except ValueError as exc:
            row.update(status="unresolved", reason=str(exc))
        results.append(row)
    evaluated = [r for r in results if r["status"] == "evaluated"]
    return dict(schema="daedalus.app_landmark_influence.v1",
                input_sha256=validated["input_sha256"], provenance=validated["provenance"],
                full_heldout_max_mm=validated["results"]["rigid"]["heldout_max_mm"],
                omissions=results,
                largest_shift_id=max(evaluated, key=lambda r: r["heldout_max_shift_mm"])["omitted_id"] if evaluated else None,
                scope="Rigid fits omit one anchor at a time. Held-out points never fit the transform. "
                      "Sensitivity is not proof of a bad correspondence. No anchor is automatically removed.")


def controls():
    raw = FIXTURE.read_bytes()
    doc = json.loads(raw)
    doc["landmarks"][0]["observed"][0] += .04
    altered = (json.dumps(doc, indent=2) + "\n").encode()
    return dict(schema="daedalus.app_landmark_influence_controls.v1",
                identity=audit(raw), shifted_anchor=audit(altered))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("landmarks", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.landmarks.read_bytes()) if args.landmarks else controls(),
                     indent=2, allow_nan=False))
