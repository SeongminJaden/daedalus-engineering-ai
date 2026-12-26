"""Identify source-relative bushing clearance sign changes in a complex workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts import compare_complex_bore_return as bore
from scripts import compare_complex_camera_pair as source
from scripts import screen_complex_pin_ellipse as ellipse
from scripts import screen_complex_bushing_quantization as quantize
from scripts import audit_web_bushing_bank_camera as camera
from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_bore_depth import FRACTIONS
from scripts.prepare_animated_slide import parse
from scripts.screen_workcell_tilted_bores import AZIMUTHS, profile


def measure(name, candidate, with_camera=True):
    raw = source.source_bytes(name)
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    doc, _ = parse(candidate)
    if (doc.get("animations") or doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1
            or any("uri" in item for item in doc["buffers"] + doc.get("images", []))):
        raise ValueError("Only self-contained static GLB scenes are supported")
    a, b = bore.load(raw), bore.load(candidate)
    names = sorted(n for n in a.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected source bushing roster")
    rows = []
    for node in names:
        ref, actual = bore.mesh_at(a, node), bore.mesh_at(b, node)
        center = ref.bounds.mean(axis=0)
        lo, hi = ref.bounds[:, 1]
        flips, unresolved, resolved, max_delta, witness = 0, 0, 0, None, None
        for fraction in FRACTIONS:
            y = lo + fraction * (hi - lo)
            before = profile(ref, center[[0, 2]], y)
            after = None if actual is None else profile(actual, center[[0, 2]], y)
            if before is None:
                raise ValueError("Invalid source section")
            for angle in ellipse.ANGLES:
                for azimuth in ((0.,) if angle == 0 else AZIMUTHS):
                    theta = np.deg2rad(azimuth)
                    direction = np.array([np.cos(theta), np.sin(theta)])
                    offset = (y - center[1]) * np.tan(np.deg2rad(angle)) * direction
                    x = ellipse.ellipse_margin(before, offset, angle, direction)
                    z = ellipse.ellipse_margin(after, offset, angle, direction)
                    if x is None or z is None:
                        unresolved += 1
                        continue
                    resolved += 1
                    max_delta = abs(x - z) if max_delta is None else max(max_delta, abs(x - z))
                    if (x > 0) != (z > 0):
                        flips += 1
                        row = dict(fraction=fraction, tilt_deg=angle, azimuth_deg=azimuth,
                                   source_metric_um=x, candidate_metric_um=z)
                        if witness is None or abs(z - x) > abs(witness["candidate_metric_um"] - witness["source_metric_um"]):
                            witness = row
        rows.append(dict(node=node, changed_sign=flips, resolved=resolved, unresolved=unresolved,
                         max_metric_delta_um=max_delta, witness=witness))
    ranked = sorted((r for r in rows if r["changed_sign"]), key=lambda r: (-r["changed_sign"], r["node"]))
    selected = [r["node"] for r in ranked[:3]]
    views = dict(status="not_requested", nodes=selected)
    if with_camera and selected:
        try:
            views = dict(status="sampled", nodes=selected, rows=camera.compare(raw, candidate, selected))
        except (ValueError, KeyError) as exc:
            views = dict(status="unresolved", nodes=selected, reason=str(exc))
    elif with_camera:
        views = dict(status="no_changed_sign_nodes", nodes=[])
    return dict(schema="daedalus.complex_pin_clearance_witness.v1", source=name, source_sha256=PINS[name],
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), nodes=rows, camera=views,
                changed_sign_samples=sum(r["changed_sign"] for r in rows),
                unresolved_samples=sum(r["unresolved"] for r in rows),
                scope="Source-relative affine ellipse metric at sampled planes and tilts. "
                      "Camera rays are sparse and selected on sign-change count. "
                      "No continuous clearance, rendered detection or service provenance is established.")


def controls(with_camera=True):
    name = "complex-workcell-002.glb"
    raw = source.source_bytes(name)
    candidate, shift = quantize.quantize(raw, 12)
    result = measure(name, candidate, with_camera)
    return dict(schema="daedalus.complex_pin_clearance_witness_control.v1", synthetic=True,
                bits_per_axis=12, max_vertex_shift_um=shift * 1e6, measurement=result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", choices=tuple(PINS), nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--no-camera", action="store_true")
    args = p.parse_args()
    if bool(args.source) != bool(args.candidate):
        p.error("Provide both source and candidate, or neither for the synthetic control")
    result = measure(args.source, args.candidate.read_bytes(), not args.no_camera) if args.source else controls(not args.no_camera)
    print(json.dumps(result, indent=2, allow_nan=False))
