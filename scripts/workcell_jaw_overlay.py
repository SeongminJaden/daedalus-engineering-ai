"""Measure the cost of selectively replacing WEB 400 jaw contact surfaces."""
from hashlib import sha256
import json

import numpy as np
import trimesh

from scripts.workcell_jaw_patch import AXES, BOUND, CENTRES_M, LAYER, choose, fixtures, lattice, load, read
from scripts.workcell_jaw_center import ROOT

PARENT = "eed5f0b2a1e45dee0f2a93d02e6507302c10b6f4e12e591656410cc93ac72567"
FILE = "workcell-jaw-overlay-v1.glb"


def subset(layer, names):
    out = trimesh.Scene()
    prototype, = layer.geometry
    out.geometry[prototype] = layer.geometry[prototype].copy()
    for name in sorted(names):
        pose, key = layer.graph[name]
        if key != prototype:
            raise ValueError("Expected one shared surface")
        out.graph.update(frame_to=name, matrix=pose, geometry=prototype)
    return out.export(file_type="glb", include_normals=False)


def midpoints(scene, name):
    _, i, k = name.split("-")
    center = np.array(CENTRES_M[int(i)])*1000 + np.array([int(k)%3-1, 1-int(k)//3])*70
    pose, key = scene.graph[name]
    v = scene.geometry[key].copy().apply_transform(pose).vertices*1000
    if v[:, 1].max() > 796:
        raise ValueError("Unexpected upper face")
    # Clip the flange below the lower finger face, including all crossing edges.
    a, b = v[scene.geometry[key].edges_unique].transpose(1, 0, 2)
    keep = (a[:, 1] < 766) != (b[:, 1] < 766)
    a, b = a[keep], b[keep]
    cuts = a+(b-a)*((766-a[:, 1])/(b[:, 1]-a[:, 1]))[:, None]
    v = np.vstack([v[v[:, 1] >= 766], cuts])
    xz = v[:, [0, 2]]-center
    results = []
    for axis in AXES:
        x = xz@axis
        z = xz@[-axis[1], axis[0]]
        # Both global extrema must occur inside the narrowest translated finger strip.
        inside = abs(z) <= 11.5
        if (not inside.any() or max(abs(x)) >= 27.5 or
                x[inside].min() != x.min() or x[inside].max() != x.max()):
            raise ValueError("Uncertified jaw support")
        results.append(round(float(x.min()+x.max())/2, 6)*1000)
    return np.array(results)


def study():
    prior = json.loads(read("workcell-web-400-jaw-patch.json", PARENT))
    raw = read("workcell-bushing-collision-v1.glb", LAYER)
    layer = load(raw)
    names = sorted(prior["screens"]["export"]["failed_sites"])
    blob = subset(layer, names)
    small = load(blob)
    if sorted(small.graph.nodes_geometry) != names:
        raise ValueError("Changed site list")
    origins = prior["origins_um"]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    counts = {k:np.zeros(len(grids), dtype=int) for k in ("export", "selective", "full")}
    targets = {}
    for name, key, target, _, _, normals, room in fixtures():
        if key != "export":
            continue
        full = midpoints(layer, name)
        if name in names:
            selected = midpoints(small, name)
            if not np.array_equal(selected, full):
                raise ValueError("Support changed during export")
            targets[name] = selected.tolist()
        else:
            selected = target
        for idx, (jaws, pins) in enumerate(grids):
            gaps = (room-pins@normals.T).min(axis=1)
            for label, values in (("export", target), ("selective", selected), ("full", full)):
                counts[label][idx] += choose(values, gaps, 5, jaws=jaws, pins=pins)["status"] == "pass"
    if counts["export"].tolist() != prior["screens"]["export"]["passes_by_origin"]:
        raise ValueError("Baseline changed")
    return dict(schema="daedalus.jaw_overlay.v1", parent_sha256=PARENT, layer_sha256=LAYER,
                overlay_sha256=sha256(blob).hexdigest(), full_bytes=len(raw), overlay_bytes=len(blob),
                targets_um=targets, origins_um=origins, passes={k:v.tolist() for k,v in counts.items()},
                scope="Only jaw targets use the overlay. Source bores held fixed. Visual mesh unchanged. "
                      "Sites selected from the same 25-origin evaluation."), blob


if __name__ == "__main__":
    report, blob = study()
    (ROOT/FILE).write_bytes(blob)
    print(json.dumps(report, indent=2, allow_nan=False))
