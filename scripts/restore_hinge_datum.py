"""Rebuild the two-node job 413 fixture around a supplied CAD hinge frame."""
import argparse
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hinge_datum import replay


def restore(reference, exported, destination):
    source = trimesh.load_scene(reference, process=False)
    result = trimesh.load_scene(exported, process=False)
    if set(result.graph.nodes_geometry) != {"base", "hinge"}:
        raise ValueError("Expected the two mesh nodes from the hinge fixture")
    frame, _ = source.graph["hinge"]
    base, base_mesh = result.graph["base"]
    moving, cover_mesh = result.graph["hinge"]
    restored = trimesh.Scene()
    restored.add_geometry(result.geometry[base_mesh], node_name="base", geom_name="base", transform=base)
    restored.graph.update(frame_from=restored.graph.base_frame, frame_to="hinge", matrix=frame)
    restored.add_geometry(result.geometry[cover_mesh], node_name="cover", geom_name="cover",
                          parent_node_name="hinge", transform=np.linalg.solve(frame, moving))
    with destination.open("xb") as out:
        out.write(restored.export(file_type="glb"))
    before, _ = replay(exported)
    after, moved = replay(destination)
    np.testing.assert_allclose(after, before, atol=1e-8, rtol=0)
    return moved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("exported", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print("Restored tip (mm)", restore(args.reference, args.exported, args.destination))
