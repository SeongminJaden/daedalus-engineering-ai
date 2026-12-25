"""Compare a local GLB with the pinned synthetic screened workcell."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_visibility_return import at_time, classify, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_web_occlusion_workcell import TARGET, TIME, digest, prepare


def compare(candidate, views=("elevated", "original"), source=None):
    if not views or len(set(views)) != len(views) or any(v not in VIEWS for v in views):
        raise ValueError("Expected distinct registered camera views")
    if source is None:
        source, _ = prepare()
    reference = at_time(geometry(source), TIME)
    try:
        supplied = at_time(geometry(candidate), TIME)
    except ValueError as exc:
        return dict(schema="daedalus.web_occlusion_return.v1", status="unresolved",
                    source_sha256=digest(source), supplied_sha256=digest(candidate), reason=str(exc), rows=[])
    vertices = reference[1][TARGET][0]
    rows = []
    for view in views:
        eye = np.asarray(VIEWS[view])
        counts = {}
        for _, ray, in_frame in camera_rays(vertices, eye):
            a = classify(reference, TARGET, eye, ray) if in_frame else "outside_frame"
            b = classify(supplied, TARGET, eye, ray) if in_frame else "outside_frame"
            key = a + "_to_" + b
            counts[key] = counts.get(key, 0) + 1
        rows.append(dict(view=view, transitions=counts))
    return dict(schema="daedalus.web_occlusion_return.v1", status="measured",
                source_sha256=digest(source), supplied_sha256=digest(candidate), target=TARGET,
                time_s=TIME, rows=rows,
                scope="25 fixed source-projected rays per view at one time. "
                      "Opaque triangles only, not rendered detection or service provenance.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
