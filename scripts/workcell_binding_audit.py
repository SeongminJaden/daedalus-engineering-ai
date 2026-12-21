"""Audit named instance groups and world bounds independently after GLB decoding."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_instances import ROOT, load, minimum_radius
from scripts.workcell_reuse import LIMIT_M


def bounds(scene, node):
    pose, key = scene.graph[node]
    points = scene.geometry[key].vertices @ pose[:3, :3].T + pose[:3, 3]
    if not len(points) or not np.isfinite(points).all():
        raise ValueError("Invalid world geometry")
    return np.array([points.min(axis=0), points.max(axis=0)])


def audit(reference, candidate):
    expected = set(reference.graph.nodes_geometry)
    found = set(candidate.graph.nodes_geometry)
    groups, origins = defaultdict(set), defaultdict(set)
    offsets, shapes = {}, {}
    for node in sorted(expected & found):
        src = reference.graph[node][1]
        dst = candidate.graph[node][1]
        groups[src].add(dst)
        origins[dst].add(src)
        delta = bounds(candidate, node) - bounds(reference, node)
        center = float(np.linalg.norm(delta.mean(axis=0)))
        extent = float(np.max(np.abs(delta[1] - delta[0])))
        if center > LIMIT_M:
            offsets[node] = center * 1e6
        if extent > 2 * LIMIT_M:
            shapes[node] = extent * 1e6
    split = {k: len(v) for k, v in groups.items() if len(v) > 1}
    merged = sorted(sorted(v) for v in origins.values() if len(v) > 1)
    return dict(named_matches=len(expected & found), missing_names=sorted(expected-found),
                extra_names=sorted(found-expected), split_groups=split, merged_sources=merged,
                center_shift_um=offsets, extent_change_um=shapes, referenced_meshes=len({candidate.graph[n][1] for n in found}),
                bindings_and_bounds_match=expected == found and not (split or merged or offsets or shapes))


def pin_gap(source, decoded, node):
    if node not in decoded.graph.nodes_geometry:
        return None
    axis = bounds(source, node).mean(axis=0)[[0, 2]]
    pose, key = decoded.graph[node]
    vertices = decoded.geometry[key].vertices @ pose[:3, :3].T + pose[:3, 3]
    triangles = vertices[decoded.geometry[key].faces][:, :, [0, 2]]
    return (minimum_radius(triangles - axis) - .00998) * 1e6


def study(candidate=None):
    ref = json.loads((ROOT / "workcell-reuse-001.json").read_bytes())
    raw = (ROOT / "workcell-reuse-001.glb").read_bytes()
    flat = (ROOT / "complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest() != ref["sha256"] or sha256(flat).hexdigest() != ref["source_sha256"]:
        raise ValueError("Changed source")
    source = load(raw)
    node = "bushing-0-1"
    def measure(data):
        decoded = load(data)
        return dict(sha256=sha256(data).hexdigest(), probe_gap_um=pin_gap(source, decoded, node),
                    **audit(source, decoded))
    result = dict(schema="daedalus.workcell_binding_audit.v1", probe_node=node, pin_diameter_mm=19.96,
                  center_limit_um=LIMIT_M*1e6,
                  extent_limit_um=2*LIMIT_M*1e6, identity=measure(raw), expanded=measure(flat),
                  scope="Named mesh partitions and axis-aligned bounds only. Missing names do not prove lost geometry.")
    if candidate is not None:
        result["candidate"] = measure(candidate)
        return result
    shifted = load(raw)
    pose, key = shifted.graph[node]
    changed = pose.copy()
    changed[0, 3] += .0001
    shifted.graph.update(frame_to=node, matrix=changed, geometry=key)
    missing = load(raw)
    missing.graph.transforms.remove_node(node)
    for label, scene in (("shift_x_100um", shifted), ("removed_node", missing)):
        result[label] = measure(scene.export(file_type="glb", include_normals=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
