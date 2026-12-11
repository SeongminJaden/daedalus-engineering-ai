"""Generate two synthetic fixture covers with identical closed geometry and opposite hinge locations."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import trimesh


def build(pivot_x):
    scene = trimesh.Scene()
    scene.add_geometry(trimesh.creation.box(extents=(.2, .01, .1)),
                       geom_name="base", node_name="base",
                       transform=trimesh.transformations.translation_matrix((.1, -.01, 0)))
    scene.graph.update(frame_from=scene.graph.base_frame, frame_to="hinge",
                       matrix=trimesh.transformations.translation_matrix((pivot_x, 0, 0)))
    scene.add_geometry(trimesh.creation.box(extents=(.2, .01, .1)), parent_node_name="hinge",
                       geom_name="cover", node_name="cover",
                       transform=trimesh.transformations.translation_matrix((.1-pivot_x, 0, 0)))
    return scene.export(file_type="glb")


def replay(path):
    scene = trimesh.load_scene(path, process=False)
    hinge, _ = scene.graph["hinge"]
    if "cover" in scene.graph.nodes:
        if scene.graph.transforms.parents["cover"] != "hinge":
            raise ValueError("Cover is not directly attached to the reference hinge")
        cover, geometry = scene.graph["cover"]
    else:
        cover, geometry = scene.graph["hinge"]
        if geometry is None:
            raise ValueError("Neither the hinge nor its named cover carries geometry")
    vertices = np.unique(trimesh.transform_points(scene.geometry[geometry].vertices, cover), axis=0)
    # Select the centre of the named cover's +X end in the rest pose.
    tip = vertices[np.isclose(vertices[:, 0], vertices[:, 0].max())].mean(axis=0)
    turn = trimesh.transformations.rotation_matrix(np.pi / 2, (0, 0, 1))
    moved = trimesh.transform_points([tip], hinge @ turn @ np.linalg.inv(hinge))[0]
    return vertices, 1000 * moved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    covers = []
    for label, pivot in (("left", 0.), ("right", .2)):
        path = args.directory / f"{label}-hinge.glb"
        path.write_bytes(build(pivot))
        vertices, moved = replay(path)
        covers.append(vertices)
        expected = (0., 200., 0.) if label == "left" else (200., 0., 0.)
        np.testing.assert_allclose(moved, expected, atol=1e-4)
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest(), "tip_mm", moved.round(5))
    np.testing.assert_allclose(covers[0], covers[1], atol=1e-8, rtol=0)
