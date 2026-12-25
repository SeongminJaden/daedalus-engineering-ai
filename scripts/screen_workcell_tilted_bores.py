"""Screen sampled rigid-pin tilt against registered workcell bore sections."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import bore_radius
from scripts.compare_workcell_bore_depth import reference
from scripts.compare_workcell_bore_returns import ROOT, SOURCE_NAME, digest

ANGLES = (0., .05, .1, .15)
AZIMUTHS = (0., 90., 180., 270.)


def profile(mesh, center, y):
    segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
    if segments is None or not len(segments):
        return None
    try:
        centered_radius = bore_radius(segments, center)
    except ValueError:
        return None
    points = np.asarray(segments)[:, :, [0, 2]] - center
    radii = np.linalg.norm(points, axis=2)
    inner = points[np.all((radii > .0098) & (radii < .0102), axis=1)]
    return centered_radius, inner


def section_gap(section, offset, tilt_deg, pin_radius=.00998):
    """Conservative circular envelope at a section, with the axis inside the bore."""
    if section is None:
        return None
    centered_radius, inner = section
    if np.linalg.norm(offset) >= centered_radius:
        return None
    a, d = inner[:, 0]-offset, inner[:, 1]-inner[:, 0]
    t = np.clip(-np.einsum("ij,ij->i", a, d)/np.einsum("ij,ij->i", d, d), 0, 1)
    distance = np.linalg.norm(a+t[:, None]*d, axis=1).min()
    return float((distance-pin_radius/np.cos(np.deg2rad(tilt_deg)))*1e6)


def screen(candidate=None):
    source = (ROOT / SOURCE_NAME).read_bytes()
    sha, refs = reference()  # verifies source and reference hashes
    blob = source if candidate is None else candidate
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    nodes = set(scene.graph.nodes_geometry)
    middle = {r["node"]: r["y_m"] for r in refs if r["fraction"] == .5}
    rows = []
    for ref in refs:
        name = ref["node"]
        mesh = None
        if name in nodes:
            transform, geom = scene.graph[name]
            mesh = scene.geometry[geom].copy()
            mesh.apply_transform(transform)
        section = None if mesh is None else profile(mesh, np.array(ref["center_xz_m"]), ref["y_m"])
        for angle in ANGLES:
            for azimuth in ((0.,) if angle == 0 else AZIMUTHS):
                direction = np.array([np.cos(np.deg2rad(azimuth)), np.sin(np.deg2rad(azimuth))])
                offset = (ref["y_m"]-middle[name])*np.tan(np.deg2rad(angle))*direction
                gap = section_gap(section, offset, angle)
                rows.append(dict(node=name, fraction=ref["fraction"], tilt_deg=angle,
                                 azimuth_deg=azimuth, clearance_lower_um=gap))
    summary = []
    for angle in ANGLES:
        group = [r for r in rows if r["tilt_deg"] == angle]
        known = [r for r in group if r["clearance_lower_um"] is not None]
        worst = min(known, key=lambda r:r["clearance_lower_um"], default=None)
        summary.append(dict(tilt_deg=angle, samples=len(group), unresolved=len(group)-len(known),
                            nonpositive_bounds=sum(r["clearance_lower_um"] <= 0 for r in known), worst=worst))
    return dict(schema="daedalus.web_tilted_bore_screen.v1", source_sha256=sha,
                supplied_sha256=digest(blob), summary=summary,
                scope="Three fixed source-depth planes, four azimuths and a mid-depth pivot. "
                      "Circular envelopes circumscribe tilted pin sections. Nonpositive lower "
                      "bounds are inconclusive. No continuous fit or service behavior is certified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(screen(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
