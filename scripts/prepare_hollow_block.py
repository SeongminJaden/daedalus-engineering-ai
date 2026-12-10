"""Build and measure an oriented two-shell GLB for a synthetic hollow fixture."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def build(include_cavity):
    outer = trimesh.creation.box(extents=[.08, .06, .04])
    shells = [outer]
    if include_cavity:
        inner = trimesh.creation.box(extents=[.04, .03, .02])
        inner.apply_translation([.012, 0, 0])
        inner.invert()
        shells.append(inner)
    return trimesh.util.concatenate(shells).export(file_type="glb")


def measure(blob, *, shells=False):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("A positive, closed, consistently wound mesh is required")
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                bounds_mm=(mesh.bounds * 1000).tolist(),
                signed_volume_cm3=float(mesh.volume * 1e6),
                centroid_mm=(mesh.center_mass * 1000).tolist())
    if shells:
        parts = mesh.split(only_watertight=False, repair=False)
        if not all(part.is_watertight for part in parts):
            raise ValueError("Each shell must be closed")
        result["triangles"] = len(mesh.faces)
        result["shell_volumes_cm3"] = sorted(float(part.volume * 1e6) for part in parts)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path)
    parser.add_argument("--shells", action="store_true",
                        help="Include signed component volumes (requires scipy or networkx)")
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes(), shells=args.shells), indent=2))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        records = {}
        for name, cavity in [("hollow-block", True), ("solid-control", False)]:
            blob = build(cavity)
            result = measure(blob, shells=args.shells)
            expected_volume = 168 if cavity else 192
            expected_x = -24 * 12 / 168 if cavity else 0
            np.testing.assert_allclose(result["signed_volume_cm3"], expected_volume, rtol=1e-6)
            np.testing.assert_allclose(result["centroid_mm"], [expected_x, 0, 0], atol=1e-6)
            (args.output / f"{name}.glb").write_bytes(blob)
            records[name] = result
        assert records["hollow-block"]["bounds_mm"] == records["solid-control"]["bounds_mm"]
        print(json.dumps(records, indent=2))
