"""Select the smallest aligned GLB preserving the source pin decisions."""

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def minimum_radius(projected):
    """Distance to the union of filled triangles projected onto the YZ plane."""
    edges = np.roll(projected, -1, axis=1) - projected
    sides = cross(edges, -projected)
    if ((sides > 0).all(axis=1) | (sides < 0).all(axis=1)).any():
        return 0.0
    squared = (edges * edges).sum(axis=2)
    dot = -(projected * edges).sum(axis=2)
    fraction = np.divide(dot, squared, out=np.zeros_like(dot), where=squared > 0)
    nearest = projected + np.clip(fraction, 0, 1)[..., None] * edges
    return float(np.linalg.norm(nearest, axis=2).min())


def component_count(mesh):
    # Count connected vertex groups without requiring SciPy for mesh.body_count.
    parents = list(range(len(mesh.vertices)))

    def root(vertex):
        while parents[vertex] != vertex:
            parents[vertex] = parents[parents[vertex]]
            vertex = parents[vertex]
        return vertex

    for a, b in mesh.edges_unique:
        parents[root(a)] = root(b)
    return len({root(i) for i in np.flatnonzero(mesh.referenced_vertices)})


def measure(data, radius, offsets):
    mesh = trimesh.load_scene(io.BytesIO(data), file_type="glb", process=False).to_mesh()
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("Empty or nonfinite geometry")
    if not mesh.is_watertight or not mesh.is_winding_consistent:
        return {"reason": "invalid_topology"}
    projected = mesh.triangles[:, :, 1:]
    gaps = [(minimum_radius(projected - [offset * 1e-6, 0]) - radius) * 1e6
            for offset in offsets]
    return dict(triangles=len(mesh.faces), components=component_count(mesh),
                euler=int(mesh.euler_number), gaps_um=gaps,
                passes=[gap >= 0 for gap in gaps])


def evaluate_candidate(data, radius, offsets, source):
    try:
        result = measure(data, radius, offsets)
    except (OSError, ValueError, IndexError, KeyError) as error:
        return {"reason": str(error)}
    if "reason" in result:
        return result
    if any(result[key] != source[key] for key in ("components", "euler")):
        result["reason"] = "topology_changed"
    elif result["passes"] != source["passes"]:
        result["reason"] = "clearance_decision_changed"
    elif len(data) >= source["bytes"]:
        result["reason"] = "no_size_reduction"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("protocol", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidates", type=Path, nargs="+")
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text())
    radius = float(protocol["pin_radius_m"])
    offsets = [float(value) for value in protocol["offset_y_um"]]
    if not offsets or radius <= 0 or not np.isfinite([radius, *offsets]).all():
        parser.error("Provide a positive finite radius and finite offsets")
    source_data = args.source.read_bytes()
    source = dict(path=str(args.source), bytes=len(source_data),
                  sha256=hashlib.sha256(source_data).hexdigest())
    source.update(measure(source_data, radius, offsets))
    del source_data
    if "reason" in source:
        parser.error("Source failed the topology check")
    rows = []
    groups = {}
    for path in args.candidates:
        try:
            data = path.read_bytes()
        except OSError as error:
            rows.append(dict(path=str(path), reason=str(error)))
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest not in groups:
            result = dict(bytes=len(data), sha256=digest)
            result.update(evaluate_candidate(data, radius, offsets, source))
            groups[digest] = dict(paths=[], result=result)
        group = groups[digest]
        group["paths"].append(str(path))
        rows.append(dict(path=str(path), **group["result"]))
        del data
    eligible = [row for row in rows if "reason" not in row]
    best = min(eligible, key=lambda row: (row["bytes"], row["sha256"]), default=None)
    print(json.dumps(dict(protocol=protocol, source=source, candidates=rows,
                          requested_count=len(rows), unique_file_count=len(groups),
                          paths_by_sha256={key: value["paths"] for key, value in groups.items()},
                          selected=best, status="selected" if best else "refused"),
                     indent=2, allow_nan=False))
    return 0 if best else 2


if __name__ == "__main__":
    raise SystemExit(main())
