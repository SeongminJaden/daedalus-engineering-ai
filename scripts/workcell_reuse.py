"""Find translation-equivalent meshes in the frozen flat workcell without class labels."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.workcell_instances import ROOT, load, verify
from scripts.workcell_label_transfer import sample, summarize

LIMIT_M = 1.5e-7


def deviation(original, prototype, offset):
    return float(np.linalg.norm(original.vertices - (prototype.vertices + offset), axis=1).max())


def compact(scene):
    groups = defaultdict(list)
    for name in sorted(scene.graph.nodes_geometry):
        matrix, key = scene.graph[name]
        if key != name or not np.array_equal(matrix, np.eye(4)):
            raise ValueError("Expected individual meshes in world coordinates")
        mesh = scene.geometry[key]
        if mesh.visual.kind != "vertex":
            continue
        signature = (mesh.vertices.shape, mesh.faces.tobytes(), mesh.visual.vertex_colors.tobytes())
        for target in groups[signature]:
            other = scene.geometry[target]
            offset = (mesh.vertices - other.vertices).mean(axis=0)
            if deviation(mesh, other, offset) <= LIMIT_M:
                scene.graph.update(frame_to=name, matrix=trimesh.transformations.translation_matrix(offset),
                                   geometry=target)
                del scene.geometry[name]
                break
        else:
            groups[signature].append(name)
    return scene.export(file_type="glb")


def audit(source, result):
    if set(source.graph.nodes_geometry) != set(result.graph.nodes_geometry):
        raise ValueError("Placement roster changed")
    groups = defaultdict(list)
    peak = 0.
    for name, original in source.geometry.items():
        tf, key = result.graph[name]
        mesh = result.geometry[key]
        if not np.array_equal(tf[:3, :3], np.eye(3)) or not np.array_equal(mesh.faces, original.faces):
            raise ValueError("Rotation or connectivity changed")
        if original.visual.kind == "vertex":
            if not np.array_equal(original.visual.vertex_colors, mesh.visual.vertex_colors):
                raise ValueError("Vertex colours changed")
        else:
            if not (np.array_equal(mesh.visual.uv, original.visual.uv) and
                    np.array_equal(mesh.visual.material.baseColorTexture, original.visual.material.baseColorTexture)):
                raise ValueError("Tag image or UV changed")
        peak = max(peak, deviation(original, mesh, tf[:3, 3]))
        groups[key].append(name)
    if peak > LIMIT_M:
        raise ValueError("World placement outside tolerance")
    return peak, dict(groups)


def study():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    prior = json.loads((ROOT/"workcell-instances-001.json").read_bytes())
    if sha256(raw).hexdigest() != prior["source_sha256"]:
        raise ValueError("Unexpected input")
    source = load(raw)
    blob = compact(load(raw))
    decoded = load(blob)
    peak, groups = audit(source, decoded)
    probes = summarize(sample(source), sample(decoded))
    gaps = verify(source, decoded, placement_limit=LIMIT_M)
    return blob, dict(schema="daedalus.workcell_reuse.v1", stage="offline control",
                      source_sha256=prior["source_sha256"], sha256=sha256(blob).hexdigest(),
                      source_bytes=len(raw), shared_bytes=len(blob), unique_meshes=len(decoded.geometry),
                      mesh_nodes=len(decoded.graph.nodes_geometry), max_shift_um=peak*1e6,
                      unique_triangles=sum(len(m.faces) for m in decoded.geometry.values()),
                      expanded_triangles=sum(len(decoded.geometry[k].faces)*len(v) for k,v in groups.items()),
                      tolerance_um=LIMIT_M*1e6, placements=groups, patch_checks=probes,
                      min_pin_gap_um=min(r["instanced_gap_um"] for r in gaps), closed_bushings=len(gaps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    blob, report = study()
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(blob)
    print(json.dumps(report, indent=2, allow_nan=False, sort_keys=True))
