"""Compare sampled texture contrast across registered image-space scales."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_app_stress_texture import reference, surface
from scripts.audit_app_texture_minification import area_image
from scripts.build_app_return_evidence import STRESS_SOURCES

SIZES = (64, 128, 256, 512)
EDGE_THRESHOLD = 8.


def compare_images(source, supplied):
    if any(w*h > 4096**2 for w, h in (source.size, supplied.size)):
        raise ValueError("Image exceeds 4096-square pixel budget")
    # Area-reduce once, then derive the coarser levels from aligned blocks.
    a, b = (area_image(image, SIZES[-1]) for image in (source, supplied))
    rows = []
    for size in SIZES:
        block = SIZES[-1] // size
        def reduce(image):
            return image.reshape(size, block, size, block, 3).mean(axis=(1, 3))
        x, y = reduce(a), reduce(b)
        delta = np.abs(x-y)
        source_energy = supplied_energy = dot = 0.
        edge_error = edge_channels = strong_edges = reversed_edges = lost_edges = 0
        for axis in (0, 1):
            dx, dy = np.diff(x, axis=axis), np.diff(y, axis=axis)
            sx, sy = np.sum(dx*dx, axis=2), np.sum(dy*dy, axis=2)
            strength = np.max(np.abs(dx), axis=2) >= EDGE_THRESHOLD
            agreement = np.sum(dx*dy, axis=2)
            source_energy += float(sx.sum(dtype=np.float64))
            supplied_energy += float(sy.sum(dtype=np.float64))
            dot += float(agreement.sum(dtype=np.float64))
            edge_error += float(np.abs(dx-dy).sum(dtype=np.float64))
            edge_channels += dx.size
            strong_edges += int(strength.sum())
            reversed_edges += int((strength & (agreement < 0)).sum())
            lost_edges += int((strength & (np.max(np.abs(dy), axis=2) < EDGE_THRESHOLD)).sum())
        rows.append(dict(size=size, mean_absolute_rgb_error=float(delta.mean()),
                         max_absolute_rgb_error=float(delta.max()),
                         mean_absolute_edge_error=edge_error/edge_channels,
                         source_edge_energy=source_energy, supplied_edge_energy=supplied_energy,
                         edge_energy_ratio=supplied_energy/source_energy if source_energy else None,
                         edge_cosine=dot/(source_energy*supplied_energy)**.5
                         if source_energy and supplied_energy else None,
                         source_strong_edges=strong_edges, reversed_strong_edges=reversed_edges,
                         lost_strong_edges=lost_edges))
    return dict(source_dimensions=list(source.size), supplied_dimensions=list(supplied.size),
                edge_threshold_rgb_levels=EDGE_THRESHOLD, levels=rows)


def compare(case, blob):
    if case not in STRESS_SOURCES:
        raise ValueError("Expected a registered stress case")
    source = reference(STRESS_SOURCES[case])
    result = dict(schema="daedalus.app_texture_pyramid.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(),
                  scope="Aligned encoded-RGB area averages and signed adjacent-pixel edges. "
                        "No UV, rendered perception, GPU or APP result is established.")
    try:
        _, _, a = surface(source)
        _, _, b = surface(blob)
        result.update(status="measured", **compare_images(a, b))
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("case", choices=STRESS_SOURCES)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.case, args.candidate.read_bytes()), indent=2, allow_nan=False))
