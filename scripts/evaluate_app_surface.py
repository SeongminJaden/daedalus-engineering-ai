"""Measure the synthetic workcell height field at fixed world-space XY probes."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def evaluate(blob):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    triangles = mesh.triangles
    lower = triangles[:, :, :2].min(axis=1)
    upper = triangles[:, :, :2].max(axis=1)
    residuals = []
    missing = ambiguous = 0
    # Different offsets avoid systematic sampling along the source diagonals.
    for x in (np.arange(17) + .37) / 17:
        for y in (np.arange(17) + .61) / 17:
            mask = ((lower[:, 0] <= x) & (x <= upper[:, 0]) &
                    (lower[:, 1] <= y) & (y <= upper[:, 1]))
            heights = []
            for a, b, c in triangles[mask]:
                basis = np.column_stack((b[:2] - a[:2], c[:2] - a[:2]))
                if abs(np.linalg.det(basis)) < 1e-16:
                    continue
                u, v = np.linalg.solve(basis, [x - a[0], y - a[1]])
                if min(u, v, 1 - u - v) >= -1e-12:
                    heights.append(a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))
            if not heights:
                missing += 1
            elif np.ptp(heights) > 1e-9:
                ambiguous += 1
            else:
                reference = .005 * np.sin(8 * np.pi * x) * np.cos(6 * np.pi * y)
                residuals.append(1000 * (np.mean(heights) - reference))
    complete = len(residuals) == 289
    return dict(sha256=hashlib.sha256(blob).hexdigest(), probes=289,
                measured=len(residuals), missing=missing, ambiguous=ambiguous,
                rms_mm=float(np.sqrt(np.mean(np.square(residuals)))) if complete else None,
                max_abs_mm=float(np.max(np.abs(residuals))) if complete else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    print(json.dumps(evaluate(parser.parse_args().glb.read_bytes()), indent=2))
