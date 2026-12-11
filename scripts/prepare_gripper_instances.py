"""Prepare a parallel jaw gripper with shared finger geometry and a rotated mount."""
import argparse
import io
import json
import hashlib
from pathlib import Path

import numpy as np
import trimesh


def pose(x, y, z, yaw=0):
    transform = trimesh.transformations.rotation_matrix(np.deg2rad(yaw), [0, 0, 1])
    transform[:3, 3] = [x, y, z]
    return transform


def gripper(collapse=False):
    scene = trimesh.Scene()
    scene.graph.update(frame_to="tool", matrix=pose(.37, -.21, .48, 37))
    palm = trimesh.creation.box(extents=[.08, .036, .016])
    scene.add_geometry(palm, node_name="palm", geom_name="palm", parent_node_name="tool")
    finger = trimesh.creation.box(extents=[.008, .018, .05])
    scene.add_geometry(finger, node_name="left", geom_name="finger",
                       parent_node_name="tool", transform=pose(-.024, 0, .033))
    scene.graph.update(frame_from="tool", frame_to="right", geometry="finger",
                       matrix=pose(-.024 if collapse else .024, 0, .033))
    return scene.export(file_type="glb")


def measure(blob, *, include_frames=False):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
    # Measure both jaws in the original fixture frame, even if the output has baked its transforms.
    inverse_mount = np.linalg.inv(pose(.37, -.21, .48, 37))
    frames = {}
    intervals = {}
    references = []
    for name in ("left", "right"):
        transform, geometry = scene.graph.get(name)
        if include_frames:
            frames[name] = transform.tolist()
        points = trimesh.transform_points(scene.geometry[geometry].vertices, inverse_mount @ transform)
        intervals[name] = [float(points[:, 0].min()), float(points[:, 0].max())]
        references.append(geometry)
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                shared_finger_mesh=references[0] == references[1], intervals_m=intervals,
                signed_aperture_m=intervals["right"][0] - intervals["left"][1])
    if include_frames:
        result["world_from_jaw"] = frames
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path)
    parser.add_argument("--frames", action="store_true",
                        help="Include each named jaw’s local-to-world matrix (translation in metres)")
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes(), include_frames=args.frames), indent=2))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        records = {}
        for name, collapse, expected in (("gripper", False, .04), ("collapsed-control", True, -.008)):
            blob = gripper(collapse)
            result = measure(blob, include_frames=args.frames)
            if not result["shared_finger_mesh"] or abs(result["signed_aperture_m"] - expected) > 1e-8:
                raise ValueError(f"Source validation failed: {result}")
            (args.output / f"{name}.glb").write_bytes(blob)
            records[name] = result
        print(json.dumps(records, indent=2))
