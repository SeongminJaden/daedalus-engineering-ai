"""Score explicit paired APP landmarks with disjoint anchor and evaluation splits."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_app_rigid_registration import fit, transform


def compare(raw):
    doc = json.loads(raw)
    if doc.get("schema") != "daedalus.metric_landmarks.v1" or doc.get("units") != "m":
        raise ValueError("Expected versioned metre landmarks")
    provenance = doc.get("provenance")
    if (not isinstance(provenance, dict) or not all(isinstance(provenance.get(k), str) and provenance[k].strip()
            for k in ("source_id", "permitted_use"))):
        raise ValueError("Landmark provenance and permitted use are required")
    rows = doc["landmarks"]
    if not isinstance(rows, list) or not 4 <= len(rows) <= 4096:
        raise ValueError("Expected 4–4096 paired landmarks")
    ids = [r["id"] for r in rows]
    if any(not isinstance(i, str) or not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Expected unique landmark IDs")
    if any(r["split"] not in ("anchor", "heldout") for r in rows):
        raise ValueError("Unknown split")
    a = np.array([r["observed"] for r in rows], dtype=float)
    b = np.array([r["reference"] for r in rows], dtype=float)
    if a.shape != (len(rows), 3) or b.shape != a.shape or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Expected finite 3D pairs")
    if len(np.unique(b, axis=0)) != len(rows) or len(np.unique(a, axis=0)) != len(rows):
        raise ValueError("Duplicate coordinates across landmarks")
    anchors = np.array([r["split"] == "anchor" for r in rows])
    if anchors.all():
        raise ValueError("Held-out landmarks required")
    results = {}
    for label, scale in (("rigid", False), ("similarity", True)):
        model = fit(a[anchors], b[anchors], allow_scale=scale)
        errors = np.linalg.norm(transform(a, model)-b, axis=1)*1000
        results[label] = dict(scale=model[1], rotation=model[0].tolist(),
                              translation_m=model[2].tolist(),
                              anchor_rms_mm=float(np.sqrt(np.mean(errors[anchors]**2))),
                              heldout_max_mm=float(errors[~anchors].max()),
                              heldout_errors_mm={ids[i]: float(errors[i]) for i in np.flatnonzero(~anchors)})
    return dict(schema="daedalus.app_landmark_registration.v1",
                input_sha256=hashlib.sha256(raw).hexdigest(), provenance=provenance, anchor_count=int(anchors.sum()),
                heldout_count=int((~anchors).sum()), results=results,
                scope="Explicit landmark correspondences only. Similarity may conceal scale errors. "
                      "No surface, camera or APP provenance is inferred.")


def bind(raw, source_sha256, supplied_sha256):
    """Attach independently authored correspondences only to their declared assets."""
    doc = json.loads(raw)
    if doc.get("asset_sha256") != dict(source=source_sha256, supplied=supplied_sha256):
        raise ValueError("Landmark asset hashes do not match the evidence packet")
    result = compare(raw)
    result["asset_sha256"] = doc["asset_sha256"]
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("landmarks", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.landmarks.read_bytes()), indent=2, allow_nan=False))
