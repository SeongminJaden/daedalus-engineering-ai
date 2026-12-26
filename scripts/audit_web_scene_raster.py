"""Compare coarse scene instance and depth rasters in a fixed source camera."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import SHA, SOURCE
from scripts.prepare_web_threaded_fixture import digest
from scripts.project_complex_workcell_motion import project

GRID = (48, 32)
VIEWS_USED = ("original", "elevated")
TARGET = (.025, .78, 0.)
MAX_PAIRS = 50_000_000


def scene_parts(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    parts = {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom]
        vertices = trimesh.transform_points(mesh.vertices, transform)
        if name in parts or not len(mesh.faces) or not np.isfinite(vertices).all():
            raise ValueError("Invalid or ambiguous scene geometry")
        parts[name] = (vertices, np.asarray(mesh.faces))
    if not parts:
        raise ValueError("Empty scene")
    return parts


def projected(parts, eye):
    result = {}
    for name, (vertices, faces) in parts.items():
        pixels, depth = project(vertices, eye, TARGET, [0, 1, 0])
        result[name] = (np.column_stack((pixels, depth)), faces)
    return result


def crop(parts):
    points = np.concatenate([v[:, :2] for v, _ in parts.values()])
    low, high = points.min(axis=0), points.max(axis=0)
    pad = (high-low)*.05
    if np.any(pad <= 0):
        raise ValueError("Degenerate projected source")
    return low-pad, high+pad


def raster(parts, bounds, labels, grid=GRID):
    """Perspective-correct nearest opaque triangle at each grid-cell center."""
    if (not isinstance(grid, (tuple, list)) or len(grid) != 2
            or any(type(v) is not int or not 2 <= v <= limit for v, limit in zip(grid, (192, 128)))):
        raise ValueError("Invalid bounded raster grid")
    width, height = grid
    low, high = bounds
    scale = np.array(grid)/(high-low)
    depth = np.full(width*height, np.inf)
    owner = np.full(width*height, -1, dtype=int)
    total = 0
    for name in sorted(parts):
        vertices, faces = parts[name]
        for offset in range(0, len(faces), 4096):
            tri = vertices[faces[offset:offset+4096]]
            xy = (tri[:, :, :2]-low)*scale
            lo = np.maximum(np.floor(xy.min(axis=1)).astype(int), [0, 0])
            hi = np.minimum(np.floor(xy.max(axis=1)).astype(int), [width-1, height-1])
            span = np.maximum(hi-lo+1, 0)
            count = span[:, 0]*span[:, 1]
            total += int(count.sum())
            if total > MAX_PAIRS:
                raise ValueError("Raster exceeds local triangle-cell budget")
            ids = np.repeat(np.arange(len(tri)), count)
            if not len(ids):
                continue
            local = np.arange(len(ids))-np.repeat(np.cumsum(count)-count, count)
            px = lo[ids, 0]+local % span[ids, 0]
            py = lo[ids, 1]+local // span[ids, 0]
            point = np.column_stack((px+.5, py+.5))
            a, b, c = (xy[ids, i] for i in range(3))
            v, w, p = b-a, c-a, point-a
            det = v[:, 0]*w[:, 1]-v[:, 1]*w[:, 0]
            valid = np.abs(det) > 1e-12
            safe = np.where(valid, det, 1.)
            u = (p[:, 0]*w[:, 1]-p[:, 1]*w[:, 0])/safe
            z = (v[:, 0]*p[:, 1]-v[:, 1]*p[:, 0])/safe
            valid &= (u >= -1e-10) & (z >= -1e-10) & (u+z <= 1+1e-10)
            if not valid.any():
                continue
            ids, u, z, px, py = (x[valid] for x in (ids, u, z, px, py))
            inv = ((1-u-z)/tri[ids, 0, 2] + u/tri[ids, 1, 2] + z/tri[ids, 2, 2])
            d = 1/inv
            pix = py*width+px
            order = np.lexsort((d, pix))
            pix, d = pix[order], d[order]
            first = np.r_[True, pix[1:] != pix[:-1]]
            pix, d = pix[first], d[first]
            closer = d < depth[pix]-1e-10
            depth[pix[closer]], owner[pix[closer]] = d[closer], labels[name]
    return depth, owner


def source_blob():
    blob = SOURCE.read_bytes()
    if digest(blob) != SHA:
        raise ValueError("Pinned workcell digest mismatch")
    return blob


def compare(candidate):
    source = source_blob()
    report = dict(schema="daedalus.web_scene_raster.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), grid=list(GRID),
                  scope="Static opaque triangle depth and named instance samples in a source crop. "
                        "No shading, animation, rendered detection or continuous coverage.")
    try:
        a, b = scene_parts(source), scene_parts(candidate)
        names = sorted(a.keys() | b.keys())
        labels = {name: i for i, name in enumerate(names)}
        rows = {}
        for view in VIEWS_USED:
            pa, pb = projected(a, VIEWS[view]), projected(b, VIEWS[view])
            bounds = crop(pa)
            da, la = raster(pa, bounds, labels)
            db, lb = raster(pb, bounds, labels)
            ah, bh = la >= 0, lb >= 0
            same = ah & bh & (la == lb)
            errors = np.abs(da[same]-db[same])*1000
            rows[view] = dict(source_hits=int(ah.sum()), supplied_hits=int(bh.sum()),
                              lost_hits=int((ah & ~bh).sum()), added_hits=int((~ah & bh).sum()),
                              changed_instances=int((ah & bh & ~same).sum()), same_instances=int(same.sum()),
                              max_same_instance_depth_mm=float(errors.max()) if len(errors) else None,
                              source_crop_px=[v.tolist() for v in bounds])
        report.update(status="measured", views=rows, missing_nodes=sorted(a.keys()-b.keys()),
                      added_nodes=sorted(b.keys()-a.keys()))
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def remove_node(blob, name):
    doc, data = parse(blob)
    nodes = [n for n in doc["nodes"] if n.get("name") == name and "mesh" in n]
    if len(nodes) != 1:
        raise ValueError("Missing or ambiguous control node")
    del nodes[0]["mesh"]
    return encode(doc, data)


def controls():
    source = source_blob()
    return dict(schema="daedalus.web_scene_raster_controls.v1", identity=compare(source),
                omitted_pin=compare(remove_node(source, "pin-00-0")),
                omitted_roller=compare(remove_node(source, "roller-02")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
