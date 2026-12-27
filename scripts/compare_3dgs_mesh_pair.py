"""Compare declared camera-present and camera-absent meshes to synthetic splat centers."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture

MAX_BYTES = 64 * 1024 * 1024
MAX_FACES = 20_000
TOL_M = .005
SURFACE_PROXY_M = .015


def mesh(blob):
    if not blob or len(blob) > MAX_BYTES:
        raise ValueError("Expected a bounded GLB")
    scene = trimesh.load(io.BytesIO(blob), file_type="glb", process=False)
    if not isinstance(scene, trimesh.Scene):
        raise ValueError("Expected a GLB scene")
    result = scene.to_geometry()
    if (not isinstance(result, trimesh.Trimesh) or not 0 < len(result.faces) <= MAX_FACES
            or not np.isfinite(result.vertices).all()
            or np.any(result.area_faces <= 0)):
        raise ValueError("Expected a bounded, finite, nondegenerate triangle mesh")
    return result


def measure(blob, points, groups):
    surface = mesh(blob)
    distances = []
    for start in range(0, len(points), 8):
        _, d, _ = trimesh.proximity.closest_point_naive(surface, points[start:start+8])
        distances.extend(d)
    distances = np.asarray(distances)
    if not np.isfinite(distances).all():
        raise ValueError("Nonfinite surface distance")
    # Centroid sampling is an area-weighted proxy for unsupported surface, not a surface distance bound.
    reverse, _ = cKDTree(points).query(surface.triangles_center)
    area = surface.area_faces
    total_area = float(area.sum())
    if not np.isfinite(reverse).all() or not np.isfinite(total_area) or total_area <= 0:
        raise ValueError("Invalid surface area or source distances")
    far = reverse > SURFACE_PROXY_M
    return dict(sha256=hashlib.sha256(blob).hexdigest(), triangles=len(surface.faces),
                centroid_proxy=dict(total_area_m2=total_area, beyond_15mm_area_m2=float(area[far].sum()),
                                    beyond_15mm_area_fraction=float(area[far].sum()/total_area),
                                    max_centroid_distance_mm=float(reverse.max()*1000)),
                groups={name: dict(centers=int(mask.sum()), within_5mm=int((distances[mask] <= TOL_M).sum()),
                                   rms_mm=float(np.sqrt(np.mean(distances[mask]**2))*1000),
                                   max_mm=float(distances[mask].max()*1000))
                        for name in sorted(set(groups)) for mask in [groups == name]})


def compare(present, absent):
    raw = fixture.encode()
    if hashlib.sha256(raw).hexdigest() != ply.SOURCE_SHA:
        raise ValueError("Changed synthetic source")
    fields = ply.parse_ply(raw)
    points = np.column_stack([fields[k] for k in ("x", "y", "z")])
    groups = np.array([label for label, _, _ in fixture.points()])
    a, b = measure(present, points, groups), measure(absent, points, groups)
    return dict(schema="daedalus.synthetic_3dgs_mesh_pair.v1", source_sha256=ply.SOURCE_SHA,
                tolerance_m=TOL_M, centroid_proxy_tolerance_m=SURFACE_PROXY_M, camera_present=a, camera_absent=b,
                coverage_delta={k:a["groups"][k]["within_5mm"]-b["groups"][k]["within_5mm"]
                                for k in a["groups"]},
                service_provenance_verified=False, spending_authorized=False,
                scope="Declared paired meshes in the source world frame, in meters. Center-to-surface "
                      "distances and area-weighted face-centroid to nearest-center proxies do not establish topology, "
                      "appearance or causal camera effects. The synthetic splat centers are "
                      "not a physical ground-truth surface. Verify actual receipts and frames separately.")


def control_mesh(include_guard):
    """Tiny planar triangles centered on authored splats, for a local positive control."""
    points = [xyz for name, xyz, _ in fixture.points() if include_guard or name != "guard"]
    vertices = np.asarray([np.asarray(p)+v for p in points for v in
                           ((-.001, -.001, 0), (.001, -.001, 0), (0, .002, 0))])
    faces = np.arange(len(vertices)).reshape(-1, 3)
    return trimesh.Trimesh(vertices=vertices, faces=faces, process=False).export(file_type="glb")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("present", type=Path, nargs="?")
    p.add_argument("absent", type=Path, nargs="?")
    p.add_argument("--control", action="store_true")
    a = p.parse_args()
    if a.control and not (a.present or a.absent):
        result = compare(control_mesh(True), control_mesh(False))
        result["synthetic_control"] = True
    elif not a.control and a.present and a.absent:
        if max(a.present.stat().st_size, a.absent.stat().st_size) > MAX_BYTES:
            p.error("GLB exceeds local size limit")
        result = compare(a.present.read_bytes(), a.absent.read_bytes())
    else:
        p.error("Provide two meshes or --control")
    print(json.dumps(result, indent=2, allow_nan=False))
