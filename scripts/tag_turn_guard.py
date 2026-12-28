"""Occlusion sensitivity of a matched interpolation comparison."""
import json

import numpy as np

from scripts import tag_turn_visibility as visibility

payload = visibility.payload


def guard(center, width_mm):
    # Horizontal opaque strip, 100 mm above the tag and 120 mm along Z.
    half = width_mm/2000
    corners = np.array([[x, .1, z] for x in (-half, half) for z in (-.06, .06)])
    return (center+corners)[[[0, 1, 2], [2, 1, 3]]]


def count(visible, errors):
    return [int(row[mask].sum()) if mask.any() else None
            for mask, row in zip(visible, errors, strict=True)]


def report():
    blob, camera, pixels = payload.inputs()
    step = payload.audit.channel.control.build()[0]
    source = payload.projection(blob, camera)
    errors = payload.mismatches(source, payload.projection(step, camera), pixels)
    if payload.mismatches(source, source, pixels).any():
        raise ValueError("Invalid source sampling")
    targets = visibility.probe_targets(blob, camera)
    eye = np.asarray(camera["eye"])
    rows = []
    for width in (10, 30, 50, 70):
        triangles = guard(np.asarray(camera["target"]), width)
        clear = ~visibility.blocked(eye, targets.reshape(-1, 3), triangles).reshape(errors.shape)
        rows.append(dict(width_mm=width, visible=clear.sum(axis=1).tolist(),
                         mismatches=count(clear, errors)))
    return dict(schema="daedalus.tag_guard.v1", source_sha256=payload.tag.sha(blob),
                candidate_sha256=payload.tag.sha(step), times_s=payload.audit.channel.TIMES.tolist(),
                unmasked=errors.sum(axis=1).tolist(), rows=rows,
                scope="Synthetic centered stationary guard on shared rays over the same tag plane. "
                      "Null means no visible probes. No service run or detection measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
