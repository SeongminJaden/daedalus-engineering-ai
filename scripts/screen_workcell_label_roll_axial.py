"""Screen the entire shaft-height slab of a synthetic label-roll fixture."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import bore_radius
from scripts.prepare_workcell_label_roll import CENTER, build, fixture, lathe, sha
from scripts.review_workcell_label_roll import mesh_at, MAX_BYTES
from scripts.screen_workcell_label_roll_camera import SOURCE_SHA


def clip(poly, y, above):
    """Clip a convex 3D polygon against a horizontal half-space."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        ina = a[1] >= y if above else a[1] <= y
        inb = b[1] >= y if above else b[1] <= y
        if ina:
            out.append(a)
        if ina != inb:
            out.append(a + (b-a) * ((y-a[1])/(b[1]-a[1])))
    return np.asarray(out)


def closest(poly):
    """Minimum projected radius and witness height on a convex polygon."""
    xz = poly[:, [0, 2]] - CENTER[[0, 2]]
    # A fan triangle containing the axis has zero projected distance.
    for i in range(1, len(poly)-1):
        a, b, c = xz[[0, i, i+1]]
        u, v = b-a, c-a
        det = u[0]*v[1]-u[1]*v[0]
        if abs(det) > 1e-20:
            s = (-a[0]*v[1]+a[1]*v[0])/det
            t = (-u[0]*a[1]+u[1]*a[0])/det
            if s >= 0 and t >= 0 and s+t <= 1:
                return 0., float(poly[0, 1]+s*(poly[i, 1]-poly[0, 1])+t*(poly[i+1, 1]-poly[0, 1]))
    best = (float("inf"), None)
    for i in range(len(poly)):
        j = (i+1) % len(poly)
        d = xz[j]-xz[i]
        norm = float(d @ d)
        t = float(np.clip(-(xz[i] @ d)/norm, 0, 1)) if norm else 0.
        r = float(np.linalg.norm(xz[i]+t*d))
        if r < best[0]:
            best = (r, float(poly[i, 1]+t*(poly[j, 1]-poly[i, 1])))
    return best


def screen(spool, shaft):
    if (spool is None or shaft is None or not spool.is_volume or not shaft.is_volume
            or not np.isfinite(spool.vertices).all() or not np.isfinite(shaft.vertices).all()):
        return dict(status="unresolved", reason="closed_oriented_mesh_required")
    lo, hi = shaft.bounds[:, 1]
    bottom, top = spool.bounds[:, 1]
    if max(lo, bottom) >= min(hi, top):
        return dict(status="no_axial_overlap", margin_um=None)
    y = (max(lo, bottom)+min(hi, top))/2
    center = CENTER + [0, y, 0]
    section = trimesh.intersections.mesh_plane(spool, [0, 1, 0], center)
    try:
        mid = bore_radius(section, CENTER[[0, 2]])
    except (ValueError, IndexError):
        return dict(status="unresolved", reason="axis_void_section_unverified")
    shaft_r = float(np.linalg.norm(shaft.vertices[:, [0, 2]]-CENTER[[0, 2]], axis=1).max())
    best = (float("inf"), None)
    triangles = spool.triangles
    active = triangles[(triangles[:, :, 1].max(axis=1) >= lo) & (triangles[:, :, 1].min(axis=1) <= hi)]
    for tri in active:
        p = clip(tri, lo, True)
        if len(p):
            p = clip(p, hi, False)
        if len(p):
            r, height = closest(p)
            if r < best[0]:
                best = (r, height)
    if not np.isfinite(best[0]):
        return dict(status="unresolved", reason="no_clipped_surface")
    return dict(status="bounded", shaft_slab_y_m=[float(lo), float(hi)],
                midplane_margin_um=float((mid-shaft_r)*1e6),
                radial_surface_margin_um=float((best[0]-shaft_r)*1e6),
                limiting_y_m=best[1], shaft_radius_bound_mm=shaft_r*1000)


def review(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=True)
    return dict(schema="daedalus.label_roll_axial_review.v1", source_sha256=SOURCE_SHA,
                candidate_sha256=sha(blob), service_provenance_verified=False,
                candidate=screen(mesh_at(scene, "label-roll-spool"), mesh_at(scene, "label-roll-arbor")))


def controls():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed label-roll source")
    reference = review(blob)["candidate"]
    parts = fixture()
    # An inward ridge at 875 mm is invisible to the 865 mm mid-plane check.
    profile = np.array([(10,845),(57,845),(60,847),(60,850),(53,851),(53,879),
                        (60,880),(60,883),(57,885),(10,885),(10,876),(9.95,875),
                        (10,874),(10,845)])/1000
    ridge = lathe(profile)
    control = screen(ridge, parts["label-roll-arbor"])
    return dict(schema="daedalus.label_roll_axial_screen.v1", source_sha256=sha(blob),
                source=reference, synthetic_ridge=control,
                scope="Fixed-axis surface bound over the shaft-height slab. A nonpositive bound does not prove interference. "
                      "No contact, motion, manufacturing or service output is assessed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    args = p.parse_args()
    if args.candidate:
        if args.candidate.stat().st_size > MAX_BYTES:
            p.error("Candidate exceeds local size limit")
        result = review(args.candidate.read_bytes())
    else:
        result = controls()
    print(json.dumps(result, indent=2, allow_nan=False))
