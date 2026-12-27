"""Screen one static bushing's seating on its authored rectangular bin floor."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import ConvexHull

from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse, encode

SOURCE = "complex-workcell-002.glb"
BUSHING, SUPPORT = "bushing-0-0", "bin-0"


def mesh_at(scene, name):
    matches = [n for n in scene.graph.nodes_geometry if n == name]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous node: " + name)
    transform, geom = scene.graph[name]
    mesh = scene.geometry[geom].copy()
    mesh.apply_transform(transform)
    if not len(mesh.faces) or len(mesh.faces) > 100_000 or not np.isfinite(mesh.vertices).all():
        raise ValueError("Invalid or excessive mesh: " + name)
    return mesh


def clipped_polygon(triangle, lo, hi):
    """Clip a triangle to an axis-aligned rectangle in XZ."""
    polygon = [p.copy() for p in np.asarray(triangle, float)]
    for axis, bound, sign in ((0, lo[0], 1), (0, hi[0], -1),
                              (1, lo[1], 1), (1, hi[1], -1)):
        if not polygon:
            return []
        clipped = []
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            da, db = sign*(a[axis]-bound), sign*(b[axis]-bound)
            if da >= 0:
                clipped.append(a)
            if (da < 0) != (db < 0):
                clipped.append(a + (b-a)*da/(da-db))
        polygon = clipped
    return polygon


def clipped_area(triangle, lo, hi):
    """Area of a triangle clipped to an axis-aligned rectangle in XZ."""
    polygon = clipped_polygon(triangle, lo, hi)
    if len(polygon) < 3:
        return 0.
    p = np.asarray(polygon)
    return float(abs(np.dot(p[:, 0], np.roll(p[:, 1], -1))
                     - np.dot(p[:, 1], np.roll(p[:, 0], -1)))/2)


def acceleration_vector(value):
    if value is None:
        return None
    a = np.asarray(value, dtype=float)
    if a.shape != (2,) or not np.isfinite(a).all():
        raise ValueError("Expected finite horizontal acceleration in XZ")
    return a


def acceleration_direction(value):
    a = acceleration_vector(value)
    if a is None:
        return None
    length = np.linalg.norm(a)
    if not np.isfinite(length) or length == 0:
        raise ValueError("Acceleration direction must be nonzero")
    return a / length


def acceleration_interval(equations, center, height, direction):
    """Intersect support halfspaces for nonnegative acceleration along a unit direction."""
    if not np.isfinite(height) or height <= 0:
        raise ValueError("Center of mass must be above the support plane")
    lo, hi = 0., float("inf")
    lower = upper = None
    for i, (nx, nz, b) in enumerate(equations):
        offset = np.dot([nx, nz], center) + b
        slope = -np.dot([nx, nz], direction) * height / 9.80665
        if abs(slope) < 1e-15:
            if offset > 1e-12:
                return None
        elif slope > 0:
            if -offset/slope < hi:
                hi, upper = -offset/slope, i
        elif -offset/slope > lo:
            lo, lower = -offset/slope, i
    if hi < lo:
        return None
    return dict(min_m_s2=float(lo), max_m_s2=float(hi) if np.isfinite(hi) else None,
                lower_face=lower, upper_face=upper)


def inspect(blob, tolerance_mm, accel_xz=None, direction_xz=None):
    if (type(tolerance_mm) not in (int, float) or not np.isfinite(tolerance_mm)
            or tolerance_mm < 0 or len(blob) > 256*1024*1024):
        raise ValueError("Invalid tolerance or GLB size")
    accel = acceleration_vector(accel_xz)
    direction = acceleration_direction(direction_xz)
    doc, _ = parse(blob)
    if doc.get("animations"):
        raise ValueError("Static support screen does not evaluate animation")
    for name in (BUSHING, SUPPORT):
        if sum(node.get("name") == name for node in doc["nodes"]) != 1:
            raise ValueError("Missing or duplicate registered node: " + name)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    floor, part = mesh_at(scene, SUPPORT), mesh_at(scene, BUSHING)
    closed_part = part.copy()
    closed_part.merge_vertices()
    if not closed_part.is_watertight or not closed_part.is_winding_consistent:
        raise ValueError("Bushing closure or winding unresolved")
    box = floor.copy()
    box.merge_vertices()
    lo, hi = box.bounds
    # Require the authored axis-aligned solid box before using its top footprint.
    corners = np.array([[x, y, z] for x in (lo[0], hi[0])
                        for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    if (len(box.vertices) != 8 or len(box.faces) != 12 or not box.is_watertight
            or not np.allclose(np.sort(box.vertices, axis=0), np.sort(corners, axis=0), atol=1e-9, rtol=0)
            or not np.isclose(abs(box.volume), np.prod(hi-lo), rtol=1e-6, atol=1e-15)):
        raise ValueError("Support is not the registered axis-aligned box")
    bottom = part.bounds[0, 1]
    mask = ((np.max(np.abs(part.triangles[:, :, 1]-bottom), axis=1) <= 1e-8)
            & (part.face_normals[:, 1] < -1+1e-6))
    triangles = part.triangles[mask][:, :, [0, 2]]
    if not len(triangles):
        raise ValueError("No downward horizontal bottom faces")
    u, v = triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]
    area = float(np.sum(np.abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]))/2)
    overlap = sum(clipped_area(t, lo[[0, 2]], hi[[0, 2]]) for t in triangles)
    if area <= 0 or overlap > area + 1e-12:
        raise ValueError("Invalid projected bottom area")
    gap = float((bottom-hi[1])*1000)
    if abs(gap) > tolerance_mm:
        state = "floating" if gap > 0 else "penetrating"
    else:
        state = ("unsupported" if overlap <= 1e-15 else
                 "partial_seat" if overlap < area*(1-1e-8) else "seated")
    margin = load_margin = envelope = None
    if abs(gap) <= tolerance_mm and overlap > 1e-15:
        if closed_part.volume <= 0:
            raise ValueError("Bushing signed volume unresolved")
        points = [p for t in triangles for p in clipped_polygon(t, lo[[0, 2]], hi[[0, 2]])]
        hull = ConvexHull(np.unique(points, axis=0))
        center = closed_part.center_mass[[0, 2]]
        margin = float(-np.max(hull.equations[:, :2] @ center + hull.equations[:, 2])*1000)
        if accel is not None:
            height = closed_part.center_mass[1] - hi[1]
            if height <= 0:
                raise ValueError("Center of mass must be above the support plane")
            intersection = center - accel * height / 9.80665
            load_margin = float(-np.max(hull.equations[:, :2] @ intersection + hull.equations[:, 2])*1000)
        if direction is not None:
            envelope = acceleration_interval(hull.equations, center, closed_part.center_mass[1]-hi[1], direction)
    result = dict(signed_gap_mm=gap, state=state, bottom_area_mm2=area*1e6,
                footprint_overlap_mm2=overlap*1e6,
                projected_com_support_margin_mm=margin,
                supported_fraction=min(1., overlap/area) if abs(gap) <= tolerance_mm else 0.)
    if accel is not None:
        result["projected_load_margin_mm"] = load_margin
        result["required_friction_ratio"] = float(np.linalg.norm(accel)/9.80665) if load_margin is not None else None
    if direction is not None:
        result["acceleration_interval_m_s2"] = envelope
    return result


def compare(candidate, tolerance_mm=.01, accel_xz=None, direction_xz=None):
    source = source_bytes(SOURCE)
    accel = acceleration_vector(accel_xz)
    direction = acceleration_direction(direction_xz)
    a, b = inspect(source, tolerance_mm, accel, direction), inspect(candidate, tolerance_mm, accel, direction)
    result = dict(schema="daedalus.workcell_bushing_support.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                nodes=[BUSHING, SUPPORT], tolerance_mm=tolerance_mm, source=a, candidate=b,
                supported_fraction_change=b["supported_fraction"]-a["supported_fraction"],
                service_provenance_verified=False,
                scope="Horizontal downward bottom faces clipped to a static box top. "
                      "Signed COM margin uses the convex hull of contact footprints under gravity. "
                      "No contact pressure, fastening, friction or dynamic stability is established.")
    if accel is not None:
        result["horizontal_accel_xz_m_s2"] = accel.tolist()
        result["gravity_m_s2"] = 9.80665
        result["load_model"] = ("Quasi-static accelerating support frame, +Y up, uniform density. "
                                "The effective load line intersects the support plane. "
                                "Friction and transient response are unverified.")
    if direction is not None:
        result["acceleration_direction_xz"] = direction.tolist()
        result["acceleration_interval_scope"] = ("Nonnegative quasi-static acceleration along the stated direction. "
                                                "Contact hull only, with unlimited friction assumed. "
                                                "A null interval is empty or unavailable without contact.")
    return result


def shifted(delta):
    doc, binary = parse(source_bytes(SOURCE))
    node, = [n for n in doc["nodes"] if n.get("name") == BUSHING]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
        raise ValueError("Expected identity bushing root")
    node["translation"] = delta
    return encode(doc, binary)


def controls():
    return dict(schema="daedalus.workcell_bushing_support_controls.v1", synthetic=True,
                cases={name: compare(blob) for name, blob in (
                    ("identity", source_bytes(SOURCE)), ("floating", shifted([0, .0005, 0])),
                    ("penetrating", shifted([0, -.0005, 0])), ("edge", shifted([-.04, 0, 0])),
                    ("overhang", shifted([-.06, 0, 0])))})


def acceleration_controls():
    return dict(schema="daedalus.workcell_bushing_acceleration_controls.v1", synthetic=True,
                cases={name: compare(blob, accel_xz=accel) for name, blob, accel in (
                    ("stationary", source_bytes(SOURCE), [0, 0]),
                    ("accelerating", source_bytes(SOURCE), [4, 0]),
                    ("decelerating", source_bytes(SOURCE), [-4, 0]),
                    ("edge_accelerating", shifted([-.04, 0, 0]), [4, 0]),
                    ("edge_high_acceleration", shifted([-.04, 0, 0]), [8, 0]))})


def envelope_controls():
    return dict(schema="daedalus.workcell_bushing_accel_envelope_controls.v1", synthetic=True,
                cases={name: compare(blob, direction_xz=direction) for name, blob, direction in (
                    ("identity", source_bytes(SOURCE), [1, 0]),
                    ("edge_positive", shifted([-.04, 0, 0]), [1, 0]),
                    ("edge_negative", shifted([-.04, 0, 0]), [-1, 0]),
                    ("overhang_positive", shifted([-.06, 0, 0]), [1, 0]))})


def lost_acceleration(support, required):
    """Return a directional capability witness only when both contacts are assessed."""
    if isinstance(required, bool) or not isinstance(required, (float, int)) or not math.isfinite(required) or required <= 0:
        raise ValueError("Expected positive acceleration requirement")
    if "acceleration_direction_xz" not in support:
        raise ValueError("Directional support evidence required")
    a, b = (support[k]["acceleration_interval_m_s2"] for k in ("source", "candidate"))
    def contains(interval):
        return interval is not None and interval["min_m_s2"] <= required and (
            interval["max_m_s2"] is None or required <= interval["max_m_s2"])
    return (a, b) if a is not None and b is not None and contains(a) and not contains(b) else None


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--accel-xz", type=float, nargs=2, metavar=("AX", "AZ"))
    p.add_argument("--acceleration-controls", action="store_true")
    p.add_argument("--accel-direction-xz", type=float, nargs=2, metavar=("DX", "DZ"))
    p.add_argument("--envelope-controls", action="store_true")
    args = p.parse_args()
    if args.acceleration_controls and (args.candidate or args.accel_xz is not None or args.accel_direction_xz is not None or args.envelope_controls):
        p.error("Acceleration controls cannot be combined with a candidate or acceleration")
    if args.accel_xz is not None and not args.candidate:
        p.error("--accel-xz requires a candidate")
    if args.envelope_controls and (args.candidate or args.accel_direction_xz is not None or args.accel_xz is not None):
        p.error("Envelope controls cannot be combined with a candidate or acceleration")
    if args.accel_direction_xz is not None and not args.candidate:
        p.error("--accel-direction-xz requires a candidate")
    if args.candidate and args.candidate.stat().st_size > 256*1024*1024:
        p.error("Candidate exceeds local size limit")
    output = (acceleration_controls() if args.acceleration_controls else envelope_controls() if args.envelope_controls else
              compare(args.candidate.read_bytes(), accel_xz=args.accel_xz, direction_xz=args.accel_direction_xz) if args.candidate else controls())
    print(json.dumps(output,
                     indent=2, allow_nan=False))
