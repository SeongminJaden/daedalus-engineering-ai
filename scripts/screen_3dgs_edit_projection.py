"""Orthographic, DC-only synthetic splat projection for local editor controls."""
import json

import numpy as np

from scripts import audit_3dgs_editor_return as audit
from scripts import prepare_web_3dgs_fixture as fixture

VIEWS = {"front": (0., -1., 0.35), "oblique": (0.7, -1., 0.8)}
SIZE = 96
SPAN_M = 0.48
CENTER = np.array([0., 0., 0.06])
SH_DC = 0.28209479177387814


def project(blob, direction):
    fields = audit.parse_ply(blob)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")]) - CENTER
    scales = np.exp(np.column_stack([fields[f"scale_{i}"] for i in range(3)]))
    if not np.allclose(scales, scales[:, :1], rtol=1e-5, atol=1e-9):
        raise ValueError("Only isotropic splats are supported")
    if any(np.any(fields[f"f_rest_{i}"] != 0) for i in range(45)):
        raise ValueError("Only zero higher-order SH is supported")
    forward = np.asarray(direction, dtype=float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    px = xyz @ right
    py = xyz @ up
    depth = -(xyz @ forward)
    color = np.clip(0.5 + SH_DC * np.column_stack([fields[f"f_dc_{i}"] for i in range(3)]), 0, 1)
    opacity = 1 / (1 + np.exp(-np.clip(fields["opacity"], -80, 80)))
    grid = ((np.arange(SIZE) + 0.5) / SIZE - 0.5) * SPAN_M
    xx, yy = np.meshgrid(grid, grid[::-1])
    rgb = np.zeros((SIZE, SIZE, 3))
    transmittance = np.ones((SIZE, SIZE))
    for i in np.argsort(depth, kind="stable"):
        alpha = opacity[i] * np.exp(-0.5 * ((xx-px[i])**2 + (yy-py[i])**2) / scales[i, 0]**2)
        contribution = transmittance * alpha
        rgb += contribution[..., None] * color[i]
        transmittance *= 1 - alpha
    return rgb, 1 - transmittance


def controls():
    expected = audit.deletion_control("guard")
    raw = fixture.encode()
    header, body = expected.split(b"end_header\n", 1)
    altered = bytearray(body)
    import struct
    width = len(fixture.PROPERTIES) * 4
    for offset in range(0, len(altered), width):
        struct.pack_into("<f", altered, offset + fixture.PROPERTIES.index("opacity") * 4, -4.)
    candidates = {"expected": expected, "unchanged": raw, "wrong_region": audit.deletion_control("rail"),
                  "reduced_opacity": header + b"end_header\n" + altered}
    results = {}
    for name, direction in VIEWS.items():
        ref, ref_alpha = project(expected, direction)
        rows = {}
        for label, blob in candidates.items():
            rgb, alpha = project(blob, direction)
            rows[label] = dict(mean_absolute_rgb_error=float(np.abs(rgb-ref).mean()),
                               max_absolute_rgb_error=float(np.abs(rgb-ref).max()),
                               mean_absolute_alpha_error=float(np.abs(alpha-ref_alpha).mean()))
        results[name] = rows
    return dict(schema="daedalus.synthetic_splat_projection.v1", synthetic=True,
                image_size=SIZE, span_m=SPAN_M, views=results,
                scope="Local orthographic isotropic DC-only alpha compositing against the authored edit. "
                      "No editor export, perspective rendering or camera measurement.")


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
