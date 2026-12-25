"""Measure sampling-phase sensitivity of a pinned synthetic APP texture."""
import hashlib
import json

import numpy as np

from scripts.audit_app_stress_texture import reference, surface

CASE = "surface-128-4096.glb"
PHASES = (0, 5, 10, 15)


def measure(image, factor=16, phases=PHASES):
    rgb = np.asarray(image.convert("RGB"))
    h, w, _ = rgb.shape
    if (type(factor) is not int or factor < 2 or h % factor or w % factor
            or not phases or len(set(phases)) != len(phases)
            or any(type(p) is not int or not 0 <= p < factor for p in phases)):
        raise ValueError("Expected divisible dimensions and distinct in-block phases")
    blocks = rgb.reshape(h//factor, factor, w//factor, factor, 3)
    area = blocks.mean(axis=(1, 3), dtype=np.float32)
    rows, lo, hi = [], np.full_like(area, 255), np.zeros_like(area)
    for y in phases:
        for x in phases:
            sample = blocks[:, y, :, x, :].astype(np.float32)
            lo = np.minimum(lo, sample)
            hi = np.maximum(hi, sample)
            error = np.abs(sample-area)
            rows.append(dict(phase_xy=[x, y], mean_absolute_rgb_error=float(error.mean()),
                             max_absolute_rgb_error=float(error.max())))
    return dict(source_dimensions=[w,h], output_dimensions=[w//factor,h//factor],
                factor=factor, phases=rows, mean_phase_range_rgb=float((hi-lo).mean()),
                max_phase_range_rgb=float((hi-lo).max()))


def audit():
    blob = reference(CASE)
    _, _, image = surface(blob)
    return dict(schema="daedalus.app_texture_minification.v1", file=CASE,
                source_sha256=hashlib.sha256(blob).hexdigest(), **measure(image),
                scope="Nearest point samples at 16 fixed subpixel phases versus exact block means "
                      "in encoded RGB. This is a source-only aliasing control, not a renderer, "
                      "GPU measurement, perceptual score or APP result.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
