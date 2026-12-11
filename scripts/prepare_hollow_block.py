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


def containment_margin_mm(parts):
    """Minimum inward distance from inner vertices to convex outer face planes."""
    if len(parts) != 2:
        raise ValueError("Expected exactly two shells")
    inner, outer = sorted(parts, key=lambda part: part.volume)
    if not inner.volume < 0 < outer.volume or not outer.is_convex:
        raise ValueError("Expected a convex outer shell and an inward-oriented inner shell")
    normals = outer.face_normals
    offsets = np.einsum("ij,ij->i", normals, outer.triangles[:, 0])
    return float(np.min(offsets - inner.vertices @ normals.T) * 1000)


def measure(blob, *, shells=False, containment=False):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("A positive, closed, consistently wound mesh is required")
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                bounds_mm=(mesh.bounds * 1000).tolist(),
                signed_volume_cm3=float(mesh.volume * 1e6),
                centroid_mm=(mesh.center_mass * 1000).tolist())
    if shells or containment:
        parts = mesh.split(only_watertight=False, repair=False)
        if not all(part.is_watertight for part in parts):
            raise ValueError("Each shell must be closed")
        result["triangles"] = len(mesh.faces)
        result["shell_volumes_cm3"] = sorted(float(part.volume * 1e6) for part in parts)
        if containment:
            margin = containment_margin_mm(parts)
            result["containment_margin_mm"] = margin
            if margin > 0:
                # Uniform density cancels in the ratio about the centre of mass.
                inertia = mesh.moment_inertia / mesh.mass
                result["principal_inertia_per_mass_mm2"] = (np.linalg.eigvalsh(inertia) * 1e6).tolist()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path)
    parser.add_argument("--shells", action="store_true",
                        help="Include signed component volumes (requires scipy or networkx)")
    parser.add_argument("--containment", action="store_true",
                        help="Measure the signed margin of a two-shell block with a convex exterior")
    args = parser.parse_args()
    if args.containment and not args.measure:
        parser.error("--containment requires --measure")
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes(), shells=args.shells, containment=args.containment), indent=2))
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
