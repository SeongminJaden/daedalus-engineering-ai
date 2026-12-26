"""Conservative continuous pin-to-static-scene bounds for the selected workcell."""
import json

import numpy as np

from scripts import export_web_channel_candidate as export
from scripts.audit_web_pin_swept_bounds import segment_minimum
from scripts.audit_web_visibility_return import geometry
from scripts.prepare_complex_workcell_motion import TRACKS


def interval_bound(fixed_lo, fixed_hi, pin_bounds, start, end):
    lo, hi = np.asarray(pin_bounds)
    swept_lo, swept_hi = lo + np.minimum(start, end), hi + np.maximum(start, end)
    lower = np.linalg.norm(np.maximum(np.maximum(fixed_lo-swept_hi, swept_lo-fixed_hi), 0), axis=1)
    best, witness, tested = float("inf"), None, 0
    for index in np.argsort(lower):
        if lower[index] > best + 1e-12:
            break
        gap, t = segment_minimum((fixed_lo[index], fixed_hi[index]), pin_bounds, start, end)
        tested += 1
        if gap < best:
            best, witness = gap, (int(index), t)
        if best == 0:
            break
    if witness is None:
        raise ValueError("Empty fixed scene")
    return best, witness, tested


def audit():
    blob, manifest = export.candidate()
    fixed, pins, motion = geometry(blob)
    if not 0 < len(fixed) <= 600_000:
        raise ValueError("Static triangle budget exceeded")
    lo, hi = fixed.min(axis=1), fixed.max(axis=1)
    rows = []
    for name in TRACKS:
        kind, times, xyz = motion[name]
        if kind != "linear" or times[0] != 0 or times[-1] != 1:
            raise ValueError("Expected a complete linear clip")
        for i in range(len(times)-1):
            gap, (triangle, fraction), tested = interval_bound(lo, hi, pins[name].bounds, xyz[i], xyz[i+1])
            rows.append(dict(pin=name, start_s=float(times[i]), end_s=float(times[i+1]),
                             lower_bound_mm=gap*1000, witness_triangle=triangle,
                             witness_s=float(times[i]+fraction*(times[i+1]-times[i])),
                             tested_triangle_bounds=tested))
    return dict(schema="daedalus.web_static_swept_bounds.v1", source_sha256=manifest["glb_sha256"],
                static_triangles=len(fixed), intervals=rows,
                minimum_lower_bound_mm=min(r["lower_bound_mm"] for r in rows),
                scope="Pin AABB against each static triangle AABB over linear translation. "
                      "Positive bounds certify modeled separation. Zero is inconclusive. "
                      "Witnesses identify bounding boxes, not surface contact. Rotation and containment are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
