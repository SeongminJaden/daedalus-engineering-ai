"""Rotate the depth stencil around each fixed source site in WEB 400."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.measure_roller_visibility import first_hits
from scripts.workcell_orientation_spans import ROOT, SOURCE, EXPORT, SPANS, SIGNALS, bushings, load

REFERENCE = "b2e8ad54d15dfb230631bc238f1ced8031627482199d64f8569c16ee5fa11819"
ROTATIONS = tuple(range(0, 90, 5))


def depth_differences(mesh, center):
    """Central differences in the rotating probe basis."""
    az = 2*np.pi*(np.arange(16)+.5)/16
    theta = np.deg2rad(np.array(ROTATIONS)[:, None] + [0, 180, 90, 270])
    span = np.array(SPANS)[:, None, None] / 1000
    x = center[0] + .015*np.cos(az)[:, None, None, None] + span*np.cos(theta)/2
    z = center[1] + .015*np.sin(az)[:, None, None, None] + span*np.sin(theta)/2
    heights, _ = first_hits([("bushing", mesh)], 1, 1, x, z)
    if not np.isfinite(heights).all():
        raise ValueError("Missing depth sample")
    a, b, c, d = np.moveaxis(heights, -1, 0)
    return a-b, c-d, span[:, :, 0]


def sweep(mesh, center):
    """Return tilt in degrees indexed by site, opposing-ray spacing and rotation."""
    dx, dz, span = depth_differences(mesh, center)
    return np.degrees(np.arctan(np.hypot(dx, dz) / span))


def study(path):
    original = ROOT / "complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest() != SOURCE or sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected archived WEB 400 pair")
    ref = load("workcell-orientation-spans-v1.json", REFERENCE)
    signals = load("workcell-orientation-signals-v1.json", SIGNALS)
    fixed = {(r["name"], r["site"]): r["depth_deg"] for r in signals["sites"]}
    subset = {(r["name"], r["site"]): r for r in ref["depth_only_at_1_mm"]}
    source, export = bushings(original), bushings(path)
    rows, selected, persistent, peak = [], [], [], 0.
    for name, part in sorted(source.items()):
        center = part.bounds.mean(axis=0)[[0, 2]]
        peak = max(peak, float(sweep(part, center).max()))
        for j, angles in enumerate(sweep(export[name], center)):
            key = name, j
            if abs(angles[1, 0] - fixed.pop(key)) > 1e-6:
                raise ValueError("Zero rotation mismatch")
            rows.append(angles > 5)
            if angles.min() > 5:
                i, k = np.unravel_index(angles.argmin(), angles.shape)
                persistent.append(dict(name=name, site=j, min_deg=float(angles[i, k]),
                                       span_mm=SPANS[i], rotation_deg=ROTATIONS[k]))
            if key in subset:
                old = subset.pop(key)
                if not np.allclose(angles[:, 0], old["tilt_deg"], atol=1e-6, rtol=0):
                    raise ValueError("Spacing mismatch")
                selected.append(dict(name=name, site=j, reference=old["decisions"],
                                     counts=(angles > 5).sum(axis=1).tolist(),
                                     min_deg=angles.min(axis=1).tolist(), max_deg=angles.max(axis=1).tolist()))
    if fixed or subset or peak > 1e-6:
        raise ValueError("Incomplete sites or unexpected source tilt")
    flags = np.stack(rows)
    return dict(schema="daedalus.orientation_rotation.v1", source_sha256=SOURCE, export_sha256=EXPORT,
                reference_sha256=REFERENCE, signals_sha256=SIGNALS, source_max_deg=peak,
                rotations_deg=ROTATIONS, spans_mm=SPANS, threshold_deg_exclusive=5, sites=len(rows),
                above_by_span_and_rotation=flags.sum(axis=0).tolist(),
                above_all_rotations_by_span=flags.all(axis=2).sum(axis=0).tolist(),
                above_any_rotation_by_span=flags.any(axis=2).sum(axis=0).tolist(),
                above_every_span_at_zero=int(flags[:, :, 0].all(axis=1).sum()),
                above_every_span_and_rotation=int(flags.all(axis=(1, 2)).sum()), depth_only_at_1_mm=selected,
                persistent_sites=sorted(persistent, key=lambda r: -r["min_deg"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
