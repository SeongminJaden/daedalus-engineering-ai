"""Measure sampling-phase sensitivity of a pinned synthetic APP texture."""
import argparse
import hashlib
import json
from pathlib import Path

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


def area_image(image, size):
    rgb = np.asarray(image.convert("RGB"))
    h, w, _ = rgb.shape
    if type(size) is not int or size < 2 or h % size or w % size or min(h, w) < size:
        raise ValueError("Expected dimensions divisible by the output size")
    return rgb.reshape(size, h//size, size, w//size, 3).mean(axis=(1, 3), dtype=np.float32)


def compare_images(source, candidate, size=256, tolerance=2):
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        raise ValueError("Expected an integer RGB tolerance in 0–255")
    a, b = area_image(source, size), area_image(candidate, size)
    delta = np.abs(a-b)
    edges = [np.abs(np.diff(a, axis=i)-np.diff(b, axis=i)) for i in (0, 1)]
    return dict(output_dimensions=[size,size], source_dimensions=list(source.size),
                supplied_dimensions=list(candidate.size), mean_absolute_rgb_error=float(delta.mean()),
                max_absolute_rgb_error=float(delta.max()),
                pixels_above_tolerance=int(np.any(delta > tolerance, axis=2).sum()),
                mean_signed_edge_error=float(sum(e.sum() for e in edges)/sum(e.size for e in edges)),
                tolerance_rgb_levels=tolerance)


def compare(candidate, tolerance):
    blob = reference(CASE)
    _, _, expected = surface(blob)
    _, _, supplied = surface(candidate)
    try:
        result = compare_images(expected, supplied, tolerance=tolerance)
    except ValueError as exc:
        return dict(status="unresolved", reason=str(exc),
                    source_sha256=hashlib.sha256(blob).hexdigest(),
                    supplied_sha256=hashlib.sha256(candidate).hexdigest())
    return dict(schema="daedalus.app_texture_minification_return.v1", status="measured",
                source_sha256=hashlib.sha256(blob).hexdigest(),
                supplied_sha256=hashlib.sha256(candidate).hexdigest(), **result,
                scope="Encoded image-space area means and signed RGB edges at 256 pixels. "
                      "UV registration, rendering and GPU performance require separate checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--tolerance", type=int, default=2)
    args = parser.parse_args()
    result = compare(args.candidate.read_bytes(), args.tolerance) if args.candidate else audit()
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
