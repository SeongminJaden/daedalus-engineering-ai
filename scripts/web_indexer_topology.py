"""Screen connectivity of the guarded indexer’s named mesh parts."""
import argparse
import io
import json
import struct
from pathlib import Path

import trimesh
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from scripts.prepare_animated_slide import parse, encode
from scripts.web_indexer_fixture import DRIVE, WITNESS, digest, fixture
from scripts.web_indexer_guard_clearance import GUARD

PARTS = ("indexer-column", "indexer-pedestal", DRIVE, WITNESS, GUARD)


def inspect(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = {}
    for name in PARTS:
        if name not in scene.graph.nodes_geometry:
            raise ValueError("Missing named part: " + name)
        _, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.merge_vertices()
        if not len(mesh.faces):
            raise ValueError("Empty part: " + name)
        edges = mesh.edges_unique
        graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])),
                           shape=(len(mesh.vertices), len(mesh.vertices))).tocsr()
        count, labels = connected_components(graph, directed=False)
        watertight, euler = [], []
        for component in range(count):
            vertices = int((labels == component).sum())
            face_mask = labels[mesh.faces[:, 0]] == component
            face_edges = mesh.faces[face_mask]
            if not len(face_edges):
                raise ValueError("Isolated vertex: " + name)
            pairs = np.sort(np.concatenate((face_edges[:, [0,1]], face_edges[:, [1,2]],
                                             face_edges[:, [2,0]])), axis=1)
            unique, incidence = np.unique(pairs, axis=0, return_counts=True)
            watertight.append(bool(np.all(incidence == 2)))
            euler.append(vertices - len(unique) + len(face_edges))
        rows[name] = dict(components=int(count), watertight=sorted(watertight),
                          euler=sorted(euler), triangles=len(mesh.faces))
    return rows


def compare(candidate, source=None):
    source = fixture(guarded=True) if source is None else source
    result = dict(schema="daedalus.web_indexer_topology.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate),
                  scope="Welded component counts, watertightness and Euler numbers for named parts. "
                        "Matching invariants do not establish equal surfaces or assembly contact.")
    try:
        a, b = inspect(source), inspect(candidate)
        changed = [name for name in PARTS if any(a[name][k] != b[name][k]
                   for k in ("components", "watertight", "euler"))]
        result.update(source=a, supplied=b, changed_parts=changed,
                      status="review_topology" if changed else "within_screen")
    except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def open_guard(source):
    doc, raw = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == GUARD]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    acc = doc["accessors"][primitive["indices"]]
    if acc["count"] != 36:
        raise ValueError("Expected authored 12-triangle guard")
    acc["count"] -= 3
    return encode(doc, raw)


def controls():
    source = fixture(guarded=True)
    return dict(schema="daedalus.web_indexer_topology_controls.v1",
                identity=compare(source, source), open_guard=compare(open_guard(source), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
