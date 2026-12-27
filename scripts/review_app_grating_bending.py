"""Compare sampled bending section properties of the synthetic APP forearm."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import audit_app_grating_tube as tube
from scripts.prepare_animated_slide import parse

MAX_BYTES = 256 * 1024 * 1024
WELD_M = 1e-8


def loops_at(mesh, x):
    lines = trimesh.intersections.mesh_plane(mesh, [1, 0, 0], [x, 0, 0])
    if len(lines) > 8192:
        raise ValueError("Section exceeds local segment budget")
    points, graph = {}, {}
    for line in lines:
        keys = [tuple(np.rint(p[1:]/WELD_M).astype(int)) for p in line]
        if keys[0] == keys[1]:
            continue
        for k, p in zip(keys, line, strict=True):
            points.setdefault(k, p[1:])
            graph.setdefault(k, set())
        a, b = keys
        graph[a].add(b)
        graph[b].add(a)
    if not graph or any(len(v) != 2 for v in graph.values()):
        raise ValueError("Section does not contain closed degree-two loops")
    unseen, loops = set(graph), []
    while unseen:
        start = min(unseen)
        previous, current, loop = None, start, []
        while current in unseen:
            unseen.remove(current)
            loop.append(points[current])
            next_key, = graph[current]-({previous} if previous is not None else set()) if previous is not None else {min(graph[current])}
            previous, current = current, next_key
        if current != start or len(loop) < 3:
            raise ValueError("Invalid section loop")
        loops.append(np.array(loop))
    if any(len(loop) > 1024 for loop in loops):
        raise ValueError("Section exceeds local polygon budget")
    return loops


def polygon_integrals(poly):
    """Area and first/second moments in a translated section frame."""
    x, y = poly.T
    u, v = np.roll(poly, -1, axis=0).T
    cross = x*v-u*y
    signed = cross.sum()/2
    if abs(signed) < 1e-12:
        raise ValueError("Degenerate section polygon")
    sign = 1 if signed > 0 else -1
    return sign*np.array([signed, ((x+u)*cross).sum()/6, ((y+v)*cross).sum()/6,
                          ((x*x+x*u+u*u)*cross).sum()/12,
                          ((y*y+y*v+v*v)*cross).sum()/12,
                          ((2*x*y+x*v+u*y+2*u*v)*cross).sum()/24])


def convex(poly):
    # GLB positions are float32. Permit at most 0.1 micrometre of
    # half-space error on subdivided, nominally straight edges.
    edges = np.roll(poly, -1, axis=0)-poly
    lengths = np.linalg.norm(edges, axis=1)
    if np.any(lengths < 1e-12):
        return False
    delta = poly[None, :, :]-poly[:, None, :]
    distance = (edges[:, None, 0]*delta[:, :, 1]-edges[:, None, 1]*delta[:, :, 0])/lengths[:, None]
    return bool(np.all(distance >= -1e-7) or np.all(distance <= 1e-7))


def strictly_inside(points, polygon):
    edges = np.roll(polygon, -1, axis=0)-polygon
    delta = points[:, None, :]-polygon[None, :, :]
    cross = edges[None, :, 0]*delta[:, :, 1]-edges[None, :, 1]*delta[:, :, 0]
    return bool(np.all(cross > 1e-14) or np.all(cross < -1e-14))


def section(mesh, x):
    loops = loops_at(mesh, x)
    if len(loops) != 2 or not all(convex(p) for p in loops):
        raise ValueError("Expected two convex section loops")
    origin = np.mean(np.concatenate(loops), axis=0)
    local = [p-origin for p in loops]
    local.sort(key=lambda p: polygon_integrals(p)[0], reverse=True)
    outer, inner = local
    if not strictly_inside(inner, outer):
        raise ValueError("Section cavity is not strictly inside the outer loop")
    a = polygon_integrals(outer)-polygon_integrals(inner)
    area, sy, sz, yy, zz, yz = a
    if area <= 0:
        raise ValueError("Nonpositive section area")
    cy, cz = sy/area, sz/area
    # Coordinates in the slice are (y,z). I_y integrates z², I_z integrates y².
    iy, iz, iyz = zz-area*cz*cz, yy-area*cy*cy, yz-area*cy*cz
    principal = np.linalg.eigvalsh([[iy, -iyz], [-iyz, iz]])
    if principal[0] <= 0:
        raise ValueError("Invalid section inertia")
    return dict(x_m=x, area_m2=float(area), centroid_yz_m=(origin+[cy, cz]).tolist(),
                iy_m4=float(iy), iz_m4=float(iz), iyz_m4=float(iyz),
                principal_m4=principal.tolist())


def mesh(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("GLB exceeds local size limit")
    doc, _ = parse(blob)
    if doc.get("animations") or doc.get("skins"):
        raise ValueError("Expected a static forearm")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=True)
    if list(scene.graph.nodes_geometry) != ["grating-forearm"] or scene.metadata.get("animations"):
        raise ValueError("Expected one static registered forearm")
    transform, name = scene.graph["grating-forearm"]
    result = scene.geometry[name].copy()
    result.apply_transform(transform)
    if (len(result.faces) > 200_000 or not result.is_watertight or not result.is_winding_consistent
            or not np.isfinite(result.vertices).all()):
        raise ValueError("Invalid or oversized closed forearm")
    return result


def compare(candidate):
    source = tube.build()
    pinned = json.loads((Path(__file__).resolve().parents[1] /
                         "docs/physical_ai/app-grating-tube-preflight-v1.json").read_text())["input"]["sha256"]
    if tube.digest(source) != pinned:
        raise ValueError("Changed source")
    a, b = mesh(source), mesh(candidate)
    length, _, _, _ = tube.dimensions()
    rows = []
    for fraction in (.23, .51, .79):
        x = fraction*length
        before, after = section(a, x), section(b, x)
        rows.append(dict(source=before, returned=after,
                         relative_iy_change=after["iy_m4"]/before["iy_m4"]-1,
                         relative_iz_change=after["iz_m4"]/before["iz_m4"]-1))
    return dict(schema="daedalus.app_grating_bending.v1", source_sha256=pinned,
                output_sha256=tube.digest(candidate), rows=rows, service_result_verified=False,
                scope="Three sampled convex hollow sections in the source frame. Area moments "
                      "are geometric estimates. Material, loads, continuous sections and hardware are unverified.")


def review(bundle, receipt, cloud, candidate, as_of):
    try:
        bound = tube.review(bundle, receipt, cloud, candidate, as_of)
        if bound["status"] != "declared_bound":
            return dict(status="review_required", blockers=bound["blockers"], measurement=None)
        measurement = compare(candidate)
    except (ValueError, KeyError, TypeError, IndexError, OSError):
        return dict(status="review_required", blockers=["unsupported_or_invalid_section"], measurement=None)
    return dict(status="declared_bound", run_id=bound["run_id"], cloud_run_id=bound["cloud_run_id"],
                settings_sha256=bound["settings_sha256"], measurement=measurement,
                evidence_authenticity_verified=False, spending_authorized=False)


def rotated_control():
    part = mesh(tube.build())
    part.apply_transform(trimesh.transformations.rotation_matrix(np.deg2rad(10), [1, 0, 0]))
    scene = trimesh.Scene()
    scene.add_geometry(part, node_name="grating-forearm", geom_name="grating-forearm")
    return scene.export(file_type="glb", include_normals=False)


def controls():
    return dict(schema="daedalus.app_grating_bending_controls.v1", service_result=False,
                identity=compare(tube.build()), rotated_10deg=compare(rotated_control()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--identity", action="store_true")
    group.add_argument("--controls", action="store_true")
    group.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if args.controls:
        result = controls()
    elif args.identity:
        result = compare(tube.build())
    else:
        if not args.plan_as_of:
            p.error("APP review requires --plan-as-of")
        bundle, receipt, cloud, returned = args.app
        if returned.stat().st_size > MAX_BYTES:
            p.error("Return exceeds local size limit")
        result = review(json.loads(bundle.read_bytes()), json.loads(receipt.read_bytes()),
                        cloud.read_bytes(), returned.read_bytes(), args.plan_as_of)
    print(json.dumps(result, indent=2, allow_nan=False))
