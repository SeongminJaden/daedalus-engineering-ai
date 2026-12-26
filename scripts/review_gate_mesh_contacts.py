"""Resolve sampled workcell box warnings against stationary mesh triangles."""
import argparse
import io
import json
from pathlib import Path
import struct

import numpy as np
import trimesh

from scripts import review_workcell_gate_return as gate
from scripts import screen_gate_scene_obstructions as bounds

EPS = 1e-9
MAX_TRIANGLE_TESTS = 5_000_000


def triangle_box_hit(triangles, half):
    """Separating-axis test in box-local coordinates, including boundary contact."""
    if not len(triangles):
        return False
    edges = np.roll(triangles, -1, axis=1) - triangles
    basis = np.eye(3)
    normals = np.cross(edges[:, 0], edges[:, 1])[:, None, :]
    cross_axes = np.cross(edges[:, :, None, :], basis[None, None, :, :]).reshape(-1, 9, 3)
    axes = np.concatenate((np.broadcast_to(basis, (len(triangles), 3, 3)), normals, cross_axes), axis=1)
    projected = np.einsum("nvi,nai->nav", triangles, axes)
    radius = np.abs(axes) @ half
    # Scale the tolerance with each axis so unnormalized axes remain comparable.
    tolerance = EPS * np.linalg.norm(axes, axis=2)
    separated = (projected.min(axis=2) > radius + tolerance) | (projected.max(axis=2) < -radius - tolerance)
    return bool(np.any(~np.any(separated, axis=1)))


def winding_contains(triangles, point):
    """Solid-angle winding test for a closed, consistently oriented mesh."""
    a, b, c = np.moveaxis(triangles - point, 1, 0)
    la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
    numerator = np.einsum("ij,ij->i", a, np.cross(b, c))
    denominator = (la * lb * lc + np.einsum("ij,ij->i", a, b) * lc
                   + np.einsum("ij,ij->i", b, c) * la + np.einsum("ij,ij->i", c, a) * lb)
    return abs(float(np.sum(2 * np.arctan2(numerator, denominator)))) > 2 * np.pi


def mesh_data(scene, name):
    transform, geometry = scene.graph[name]
    mesh = scene.geometry[geometry].copy()
    mesh.merge_vertices()
    mesh.apply_transform(transform)
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("Invalid mesh")
    triangles = np.asarray(mesh.triangles)
    if np.any(np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0],
                                      triangles[:, 2] - triangles[:, 0]), axis=1) <= 1e-18):
        raise ValueError("Degenerate mesh triangles")
    return triangles, bool(mesh.is_watertight and mesh.is_winding_consistent)


def require_moving_boxes(scene):
    for name in gate.NAMES:
        _, geometry = scene.graph[name]
        mesh = scene.geometry[geometry].copy()
        mesh.merge_vertices()
        volume = float(np.prod(mesh.extents))
        if (volume <= 0 or not mesh.is_watertight or not mesh.is_winding_consistent
                or not mesh.is_convex or not np.isclose(abs(mesh.volume), volume, rtol=1e-5, atol=1e-15)):
            raise ValueError("Moving mesh must fill its local bounding box")


def measure(candidate):
    result = dict(schema="daedalus.gate_mesh_contacts.v1", source_sha256=gate.sha(gate.source_blob()),
                  output_sha256=gate.sha(candidate), samples=bounds.SAMPLES,
                  scope="Sampled moving rectangular solids against stationary triangles. "
                        "Surface hits include touching. Open meshes have unknown containment. "
                        "No penetration depth, continuous collision or dynamics is established.")
    try:
        moving = gate.read_scene(candidate)
        fixed = bounds.stationary_bounds(candidate)
        scene = trimesh.load_scene(io.BytesIO(candidate), file_type="glb", process=False)
        require_moving_boxes(scene)
        names = list(fixed)
        centers = np.array([fixed[n][0] for n in names])
        halves = np.array([fixed[n][1] for n in names])
        meshes, pairs, work = {}, {}, 0
        for tick in range(bounds.SAMPLES):
            time = tick / (bounds.SAMPLES - 1)
            for name in gate.NAMES:
                center, half, rotation, _ = gate.pose(moving[name], time)
                extent = np.abs(rotation) @ half
                candidates = np.flatnonzero(np.all(np.abs(centers - center) <= halves + extent + EPS, axis=1))
                for index in candidates:
                    other = names[index]
                    if other not in meshes:
                        meshes[other] = mesh_data(scene, other)
                    triangles, closed = meshes[other]
                    work += len(triangles)
                    if work > MAX_TRIANGLE_TESTS:
                        raise ValueError("Triangle test budget exceeded")
                    local = (triangles - center) @ rotation
                    surface = triangle_box_hit(local, half)
                    contained = not surface and closed and winding_contains(triangles, center)
                    state = ("surface_hit" if surface else "solid_contains_center" if contained
                             else "separated" if closed else "open_mesh_unknown")
                    key = (name, other)
                    row = pairs.setdefault(key, dict(moving=name, stationary=other,
                        expected_contact=key in bounds.EXPECTED, broadphase_samples=0,
                        surface_samples=0, containment_samples=0, unknown_samples=0, first_hit_s=None))
                    row["broadphase_samples"] += 1
                    row["surface_samples"] += int(state == "surface_hit")
                    row["containment_samples"] += int(state == "solid_contains_center")
                    row["unknown_samples"] += int(state == "open_mesh_unknown")
                    if state in ("surface_hit", "solid_contains_center") and row["first_hit_s"] is None:
                        row["first_hit_s"] = time
        rows = [pairs[k] for k in sorted(pairs)]
        result.update(status="measured", triangle_tests=work, pairs=rows,
                      unexpected_hit_pairs=sum(not r["expected_contact"] and
                                               r["surface_samples"] + r["containment_samples"] > 0 for r in rows),
                      unknown_pairs=sum(r["unknown_samples"] > 0 for r in rows))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if not args.receipt and not args.candidate:
        result = dict(schema="daedalus.gate_mesh_contact_controls.v1", synthetic=True,
                      identity=measure(gate.source_blob()), obstruction=measure(bounds.obstruction_control()))
    elif not args.receipt or not args.candidate:
        p.error("Provide both receipt and candidate")
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
