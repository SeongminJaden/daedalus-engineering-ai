"""Replay single-precision collision translations with guidance held in local coordinates."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.workcell_proxy_translation import REFERENCE
from scripts.workcell_ring_proxy import ROOT, PROXY, OFFSETS, bushings, directions, guided_margin_um, load


def round_trip(scene, origin_m):
    """Store world XZ translations as binary32, reload GLB, then subtract the origin."""
    if not np.isfinite(origin_m):
        raise ValueError("Invalid origin")
    origin = np.array([origin_m, 0., origin_m])
    shifted = trimesh.Scene()
    shifted.geometry.update(scene.geometry)
    for name in sorted(scene.graph.nodes_geometry):
        transform, key = scene.graph[name]
        matrix = transform.copy()
        matrix[:3, 3] = (matrix[:3, 3]+origin).astype(np.float32)
        shifted.graph.update(frame_to=name, matrix=matrix, geometry=key)
    blob = shifted.export(file_type="glb", include_normals=False)
    saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    if set(saved.graph.nodes_geometry) != set(scene.graph.nodes_geometry):
        raise ValueError("Changed placement names")
    shifts = {}
    for name in sorted(scene.graph.nodes_geometry):
        before, a = scene.graph[name]
        after, b = saved.graph[name]
        if not np.array_equal(after[:3,3], (before[:3,3]+origin).astype(np.float32)):
            raise ValueError("Unexpected stored translation")
        if not (np.array_equal(before[:3,:3], after[:3,:3])
                and np.array_equal(scene.geometry[a].vertices, saved.geometry[b].vertices)
                and np.array_equal(scene.geometry[a].faces, saved.geometry[b].faces)):
            raise ValueError("Geometry or rotation changed")
        shifts[name] = after[:3,3]-origin-before[:3,3]
    return shifts


def replay(path, placements):
    layer = load("workcell-bushing-collision-v1.json", PROXY)
    baseline = load("workcell-ring-proxy-v1.json", REFERENCE)
    source = ROOT / "complex-workcell-001.glb"
    proxy = ROOT / "workcell-bushing-collision-v1.glb"
    for file, key in ((source, "source_sha256"), (path, "visual_sha256"), (proxy, "collision_sha256")):
        if sha256(file.read_bytes()).hexdigest() != layer[key]:
            raise ValueError("Unexpected workcell assets")
    scene = trimesh.load_scene(proxy, process=False)
    parts, visual, contact = map(bushings, (source, path, proxy))
    names = sorted(parts)
    pivots = {k: parts[k].bounds.mean(axis=0) for k in names}
    for pivot in pivots.values():
        pivot[1] = .787
    slopes = {k: directions(visual[k], pivots[k]) for k in names}
    radius = 9.555
    reserve = baseline["radial_reserve_um"]
    adjustment = 1000*(baseline["pin_diameter_mm"]/2-radius)-reserve
    surplus = np.array([baseline["placements"][k]["margins_um"] for k in names])+adjustment
    cases = []
    for origin, shifts in placements(scene):
        distances = np.array([np.linalg.norm(shifts[k])*1e6 for k in names])
        values = np.array([[guided_margin_um(contact[k], pivots[k]-shifts[k], slope, radius)-reserve
                            for slope in slopes[k]] for k in names])
        if not np.isfinite(values).all() or (abs(values-surplus)>distances[:,None]+1e-6).any():
            raise ValueError("Translation bound exceeded")
        i, j = np.unravel_index(values.argmin(), values.shape)
        cases.append(dict(origin_xz_m=origin, max_translation_error_um=float(distances.max()),
                          failing_pairs=int((values<0).sum()), minimum_surplus_um=float(values[i,j]),
                          limiting_seat=names[i], probe_offset_um=OFFSETS[j],
                          limiting_shift_xz_um=(shifts[names[i]][[0,2]]*1e6).tolist(),
                          failures_by_seat={k:int((row<0).sum()) for k,row in zip(names,values) if row.min()<0}))
    return cases, reserve


def study(path):
    cases, reserve = replay(path, lambda scene: ((d, round_trip(scene, d)) for d in (0, 256, 512, 1024, 2048, 4096)))
    return dict(schema="daedalus.proxy_precision.v1", reference_sha256=REFERENCE, layer_sha256=PROXY,
                nominal_mm=19.1, maximum_diameter_mm=19.11, reserve_um=reserve, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
