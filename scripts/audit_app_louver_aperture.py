"""Screen straight optical access through the pinned synthetic louver section."""
import io
import json

import numpy as np
import trimesh

from scripts.compare_app_louver_sections import digest, source_bytes
from scripts.prepare_animated_slide import encode, parse

ANGLES_DEG = (0., 5., -5.)
PLANES = (-.15, 0., .15)


def projected_intervals(blob, y, angle_deg):
    """Project section segments onto the normal to parallel rays in the XZ plane."""
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    theta = np.deg2rad(angle_deg)
    normal = np.array([np.cos(theta), -np.sin(theta)])
    spans = []
    for node in scene.graph.nodes_geometry:
        transform, name = scene.graph[node]
        mesh = scene.geometry[name].copy()
        mesh.apply_transform(transform)
        cut = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
        if cut is not None and len(cut):
            projected = cut[:, :, [0, 2]] @ normal
            spans.extend(zip(projected.min(axis=1), projected.max(axis=1)))
    merged = []
    for lo, hi in sorted(spans):
        if merged and lo <= merged[-1][1] + 1e-8:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([float(lo), float(hi)])
    return merged


def shifted_blade(source):
    doc, binary = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == "louver-0008"]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale")):
        raise ValueError("Expected identity blade transform")
    node["translation"] = [0, 0, .005]
    return encode(doc, binary)


def aperture_at(spans, coordinate):
    if not spans:
        return None
    return min(max(lo-coordinate, coordinate-hi, 0.) for lo, hi in spans)


def audit():
    source = source_bytes()
    shifted = shifted_blade(source)
    rows = []
    for y in PLANES:
        for angle in ANGLES_DEG:
            ref = projected_intervals(source, y, angle)
            candidate = projected_intervals(shifted, y, angle)
            if len(ref) != 16:
                raise ValueError("Source slot correspondence unresolved")
            # The slot into which the registered blade moves in projection.
            index = 8 if angle < 0 else 7
            center = (ref[index][1]+ref[index+1][0])/2
            a, b = float(aperture_at(ref, center)*1000), float(aperture_at(candidate, center)*1000)
            rows.append(dict(y_m=y, angle_deg=angle, source_slot_center_m=float(center),
                             source_ray_radius_mm=a, shifted_ray_radius_mm=b,
                             source_passes_0_5mm=a >= .5, shifted_passes_0_5mm=b >= .5))
    return dict(schema="daedalus.app_louver_aperture.v1", source_sha256=digest(source),
                shifted_sha256=digest(shifted), rows=rows,
                scope="Parallel straight rays in three XZ sections. Radius is distance to projected "
                      "blade intervals at a fixed source slot center. This local synthetic control "
                      "does not measure airflow, rendering or APP output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
