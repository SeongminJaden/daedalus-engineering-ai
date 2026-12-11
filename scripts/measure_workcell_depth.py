"""Measure continuous radial clearance at saved vertical gauge axes in a Y slab."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def face_clearance(triangles, axis_xz, y_low, y_high, window=.02):
    """Nearest XZ distance to a triangle clipped to the slab, with a 3D witness.

    Coordinates are in metres. A square broad phase limits the search. A
    witness inside its inscribed circle supplies a global minimum because
    every discarded triangle is farther than that radius along X or Z.
    """
    if y_high <= y_low or window <= 0:
        raise ValueError("Expected a positive slab thickness and window")
    axis = np.asarray(axis_xz, dtype=float)
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    indices = np.flatnonzero((hi[:, 1] >= y_low) & (lo[:, 1] <= y_high)
                             & np.all(hi[:, [0, 2]] >= axis - window, axis=1)
                             & np.all(lo[:, [0, 2]] <= axis + window, axis=1))
    if not len(indices):
        raise ValueError("No triangles in the search window")
    tri = triangles[indices]
    a, b = tri[:, 0], tri[:, 1] - tri[:, 0]
    c = tri[:, 2] - tri[:, 0]
    def cross(u, v):
        return u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]

    # An axis piercing the projected interior has zero radial distance.
    delta = np.array([axis[0], 0., axis[1]]) - a
    det = cross(b, c)
    u = np.divide(cross(delta, c), det, out=np.zeros_like(det), where=det != 0.)
    v = np.divide(cross(b, delta), det, out=np.zeros_like(det), where=det != 0.)
    hits = a + u[:, None] * b + v[:, None] * c
    inside = ((det != 0.) & (u >= 0.) & (v >= 0.) & (u + v <= 1.)
              & (hits[:, 1] >= y_low) & (hits[:, 1] <= y_high))
    if inside.any():
        j = np.flatnonzero(inside)[0]
        return dict(radius_mm=0., witness_xyz_m=hits[j].tolist(), face_index=int(indices[j]))

    # The boundary of a clipped triangle consists of shortened original
    # edges and up to two new edges in the horizontal clipping planes.
    starts, ends, owners = [], [], []
    d = np.roll(tri, -1, axis=1) - tri
    dy = d[:, :, 1]
    endpoints = []
    for y in (y_low, y_high):
        t = np.divide(y - tri[:, :, 1], dy, out=np.zeros_like(dy), where=dy != 0.)
        endpoints.append(t)
        valid = (dy != 0.) & (t >= 0.) & (t <= 1.)
        points = tri + t[:, :, None] * d
        for i, k in ((0, 1), (1, 2), (2, 0)):
            keep = valid[:, i] & valid[:, k]
            starts.append(points[keep, i])
            ends.append(points[keep, k])
            owners.append(indices[keep])
    enter, leave = np.minimum(*endpoints).clip(min=0), np.maximum(*endpoints).clip(max=1)
    flat = (dy == 0.) & (tri[:, :, 1] >= y_low) & (tri[:, :, 1] <= y_high)
    enter[flat], leave[flat] = 0., 1.
    keep = (enter <= leave) & ((dy != 0.) | flat)
    starts.append((tri + enter[:, :, None] * d)[keep])
    ends.append((tri + leave[:, :, None] * d)[keep])
    owners.append(np.broadcast_to(indices[:, None], keep.shape)[keep])
    start = np.concatenate(starts)
    edge = np.concatenate(ends) - start
    face = np.concatenate(owners)
    projected = edge[:, [0, 2]]
    den = (projected**2).sum(axis=1)
    t = np.divide(((axis - start[:, [0, 2]]) * projected).sum(axis=1), den,
                  out=np.zeros_like(den), where=den > 0).clip(0, 1)
    points = start + t[:, None] * edge
    radii = np.linalg.norm(points[:, [0, 2]] - axis, axis=1)
    j = np.argmin(radii)
    if radii[j] >= window:
        raise ValueError("Increase the search window to certify the minimum")
    return dict(radius_mm=float(radii[j] * 1000), witness_xyz_m=points[j].tolist(),
                face_index=int(face[j]))


def compare(directory):
    from scripts.measure_workcell_bores import measure

    manifest = json.loads((directory / "manifest.json").read_text())
    centers = np.array(manifest["anchors"]["bushing"]["bounds_centers_m"])[:, [0, 2]]
    meshes, hashes = {}, {}
    for key, name in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / name
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        meshes[key] = trimesh.load_scene(path, process=False).to_mesh()
    if hashes["source"] != manifest["sha256"]:
        raise ValueError("Source mesh differs from the manifest")
    sampled = measure(meshes["export"], centers, gauge_mm=9.8)
    rows = []
    for i, (center, result) in enumerate(zip(centers, sampled)):
        if result["outcome"] != "admitted":
            continue
        axis = center + np.array(result["witness_offset_xz_mm"]) / 1000
        row = dict(index=i, axis_xz_m=axis.tolist(), sampled_export_mm=result["achieved_mm"])
        for key, mesh in meshes.items():
            row[key] = face_clearance(mesh.triangles, axis, .747, .786)
        row["export_between_samples"] = face_clearance(meshes["export"].triangles, axis, .749, .784)
        rows.append(row)
    return dict(job=400, sha256=hashes, gauge_radius_mm=9.8, slab_y_m=[.747, .786], sampled_span_y_m=[.749, .784], axes=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(compare(parser.parse_args().directory), indent=2))
