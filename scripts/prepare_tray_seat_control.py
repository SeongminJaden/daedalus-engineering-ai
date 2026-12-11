"""Prepare the job 400 bench and fourth tray floor as a paired node-selection control."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse, encode


def prepare(source, destination):
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                            "workcell-web-400-tray-nodes.json").read_text())
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != reference["source"]["sha256"]:
        raise ValueError("Expected the original job 400 workcell")
    source_scene = trimesh.load_scene(source, process=False)
    subset = trimesh.Scene()
    originals = {}
    for name in ("bench", "bin-3"):
        frame, geometry = source_scene.graph[name]
        mesh = source_scene.geometry[geometry].copy().apply_transform(frame)
        originals[name] = mesh
        subset.add_geometry(mesh, node_name=name, geom_name=name)
    document, binary = parse(subset.export(file_type="glb"))
    tray, = [node for node in document["nodes"] if node["name"] == "bin-3"]
    if set(tray) != {"name", "mesh"}:
        raise ValueError("Expected the floor vertices in world coordinates")
    result = dict(source_sha256=digest, variants={})
    destination.mkdir(parents=True, exist_ok=True)
    for filename, gap in (("flush.glb", 0.), ("raised.glb", .001)):
        if gap:
            tray["translation"] = [0., gap, 0.]
        blob = encode(document, binary)
        scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        if set(scene.graph.nodes_geometry) != set(originals):
            raise ValueError("Unexpected node selection")
        bounds = {}
        for name, original in originals.items():
            frame, geometry = scene.graph[name]
            loaded = scene.geometry[geometry].copy().apply_transform(frame)
            offset = np.array([0., gap if name == "bin-3" else 0., 0.])
            np.testing.assert_allclose(loaded.vertices, original.vertices + offset, atol=1e-8, rtol=0)
            np.testing.assert_array_equal(loaded.faces, original.faces)
            bounds[name] = loaded.bounds
        actual_gap = bounds["bin-3"][0, 1] - bounds["bench"][1, 1]
        np.testing.assert_allclose(actual_gap, gap, atol=1e-8, rtol=0)
        (destination / filename).write_bytes(blob)
        result["variants"][filename] = dict(bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
            bin_chunk_sha256=hashlib.sha256(binary).hexdigest(), seat_gap_mm=actual_gap * 1000,
            triangles=sum(len(m.faces) for m in originals.values()))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.destination), indent=2, allow_nan=False))
