"""Compare transcribed WEB 386 metrics with fixed-frame bounds on delivered GLB."""
import json
from pathlib import Path

import numpy as np

from scripts import screen_beta_volume_report as screen
from scripts.web_hollow_void_overlap import cavity


def bound(source, returned):
    # Every point on this returned outer face is outside the entire source AABB.
    span = source[1]-source[0]
    diagonal = np.linalg.norm(span)
    excess = float(np.maximum(source[0]-returned[0], returned[1]-source[1]).max())
    return dict(source_diagonal_mm=float(diagonal), lower_bound_mm=max(0., excess),
                lower_bound_pct=float(100*max(0., excess)/diagonal))


def report(root=Path("artifacts/beta")):
    evidence = screen.pair(386, root)
    meshes = evidence["meshes"]
    display = dict(job=386, source_sha256=meshes["source"]["sha256"],
                   returned_sha256=meshes["returned"]["sha256"], volume_change_percent=.002,
                   volume_change_decimals=3, area_change_percent=.001, surface_p95_percent=.0003)
    boxes = [cavity((root/name).read_bytes()) for name in screen.PAIRS[386][1:]]
    volumes = [float(np.prod(np.diff(outer, axis=0))-np.prod(np.diff(inner, axis=0)))
               for inner, outer in boxes]
    for label, v in zip(("source", "returned"), volumes, strict=True):
        if abs(v/1000-meshes[label]["volume_cm3"]) > 1e-8:
            raise ValueError("Box difference and signed volume disagree")
    return dict(display=display, display_max_pct=.0003, display_date="2026-12-28",
                volume_status=screen.evaluate(evidence, display)["display_status"],
                decoded_volume_change_pct=100*(volumes[1]/volumes[0]-1),
                outer_face=bound(boxes[0][1],boxes[1][1]),
                scope="Fixed coordinates and decoded delivery only. WEB QA sampling, stage, "
                      "normalization and registration are unknown. No current build inference.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
