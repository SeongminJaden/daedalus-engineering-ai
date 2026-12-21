"""Compare mid-height circle centres and visual bounding boxes against a fixed collision layer."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.intersections import mesh_plane

from scripts.workcell_400_audit import CONTACT_SHA256, JOB, ROOT, ROSTER, bushing_name, load, planes, read
from scripts.workcell_bore_entry import approach


def circle(segments):
    """Length-weighted algebraic circle fit with two Gauss nodes per segment."""
    a, b = segments[:, 0], segments[:, 1]
    length = np.linalg.norm(b-a, axis=1)
    if len(length) < 3 or not np.isfinite(segments).all() or length.sum() <= 0:
        raise ValueError("Insufficient ring sample")
    p = np.vstack([(a+b)/2 + sign*(b-a)/np.sqrt(12) for sign in (-1,1)])
    weights = np.sqrt(np.tile(length, 2))
    design = np.column_stack((2*p, np.ones(len(p))))
    fit, _, rank, _ = np.linalg.lstsq(design*weights[:, None], (p*p).sum(axis=1)*weights, rcond=None)
    if rank != 3:
        raise ValueError("Degenerate circle")
    return fit[:2]


def targets(mesh, height=0.5):
    if not 0 < height < 1:
        raise ValueError("Expected interior slice")
    center = mesh.bounds.mean(axis=0)
    if height != 0.5:
        center[1] = mesh.bounds[0,1] + height * mesh.extents[1]
    box = center[[0,2]]
    segments = mesh_plane(mesh, [0,1,0], center)[:, :, [0,2]] - box
    inner = np.linalg.norm(segments, axis=2) < .015
    if (inner[:,0] != inner[:,1]).any():
        raise ValueError("Unresolved inner and outer profiles")
    return dict(box=box, inner=box+circle(segments[inner[:,0]]), outer=box+circle(segments[~inner[:,0]]))


def multilevel(mesh):
    slices = [targets(mesh, h) for h in (.25,.5,.75)]
    result = {"box": slices[1]["box"]}
    for ring in ("inner", "outer"):
        points = [section[ring] for section in slices]
        for label, point in zip(("low", "mid", "high"), points):
            result[f"{ring}_{label}"] = point
        result[f"{ring}_median"] = np.median(points, axis=0)
    return result


def study(visual, multi=False):
    job = json.loads(read("workcell-web-400.json", JOB))["geometry"]
    contacts = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    layer = load(read("workcell-bushing-collision-v1.glb", contacts["collision_sha256"]))
    mesh = next(iter(layer.geometry.values()))
    origin, normals, support = planes(mesh)
    rows = []
    for kind, path in (("source", "complex-workcell-001.glb"), ("export", Path(visual).resolve())):
        scene = load(read(path, job[kind]["sha256"]))
        cases = {c["name"]:c for c in contacts["cases"] if c["axis"] == ("visual" if kind=="export" else "source")}
        items = [(bushing_name(m),m) for m in scene.dump() if bushing_name(m) in ROSTER]
        if len(items) != len(ROSTER) or {name for name,_ in items} != ROSTER:
            raise ValueError("Missing or duplicate bushing")
        for name, part in sorted(items):
            pose, _ = layer.graph[name]
            for method, target in (multilevel(part) if multi else targets(part)).items():
                offset = target - pose[[0,2],3] - origin
                if method == "box" and np.linalg.norm(offset-cases[name]["offset_xz_m"]) > 1e-12:
                    raise ValueError("Changed box control")
                gap = float((min(support-normals@offset)-.00998)*1e6)
                bracket = approach(mesh, offset)
                if (gap>0) != (bracket is None):
                    raise ValueError("Triangle sweep disagrees with facet gap")
                rows.append(dict(scene=kind, name=name, method=method, offset_xz_m=offset.tolist(),
                                 gap_um=gap, contact_mm=bracket))
    if multi:
        return dict(schema="daedalus.workcell_ring_heights.v1", source_sha256=job["source"]["sha256"],
                    export_sha256=job["export"]["sha256"], contacts_sha256=CONTACT_SHA256,
                    fractions=[.25,.5,.75], scope="Vertical 19.96 mm pin, source collision layer, "
                    "coordinate median of three section centres, no corrective motion.", rows=rows)
    return dict(schema="daedalus.workcell_ring_center.v1", source_sha256=job["source"]["sha256"],
                export_sha256=job["export"]["sha256"], contacts_sha256=CONTACT_SHA256,
                scope="Vertical 19.96 mm pin, source collision layer, mid-height ring fits, no corrective motion.",
                rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--multi", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual, args.multi), indent=2, allow_nan=False))
