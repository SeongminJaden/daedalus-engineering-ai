"""Compare GLB node transforms and baked coordinates at identical camera poses."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
import trimesh

from scripts.seam_world_reference import ROOT, PARENT, PIN, assess, checked, load_bundle

FRAME = "d1cb7b732da66c16cca21eaff9069975a0235677e4a21d794172c2c26dd6caed"


def encode(mesh, matrix):
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="part", geom_name="bushing", transform=matrix)
    return scene.export(file_type="glb", include_normals=False)


def decode(blob, source, expected):
    length, kind = struct.unpack_from("<I4s", blob, 12)
    if kind != b"JSON":
        raise ValueError("Expected GLB JSON")
    doc = json.loads(blob[20:20+length])
    node, = (n for n in doc["nodes"] if "mesh" in n)
    stored = np.array(node["matrix"]).reshape(4, 4).T
    scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    transform, key = scene.graph["part"]
    mesh = scene.geometry[key]
    if not np.array_equal(stored, expected) or not np.array_equal(transform, expected):
        raise ValueError("Node matrix mismatch")
    if not np.array_equal(mesh.vertices, source.vertices) or not np.array_equal(mesh.faces, source.faces):
        raise ValueError("Changed local geometry")
    world = scene.to_mesh().vertices
    ideal = source.vertices @ expected[:3,:3].T + expected[:3,3]
    error = float(np.linalg.norm(world-ideal, axis=1).max())
    if error > 1e-13:
        raise ValueError("Incorrect world positions")
    return world, error


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-frame-transfer-v1.json", FRAME))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    if poses["manifest_sha256"] != PIN:
        raise ValueError("Unexpected poses")
    centers = {p["view"]: p["center_xz_m"] for p in poses["poses"]}
    spec, meshes = load_bundle(directory)
    matrix = np.eye(4)
    matrix[:3,:3] = prior["rotation"]
    cases = []
    for case in prior["cases"]:
        matrix[:3,3] = case["translation_m"]
        files, images = {}, {}
        baked = {(r["view"],r["file"]): r for r in case["results"] if r["mode"] == "inverse_glb"}
        for name, mesh in meshes.items():
            blob = encode(mesh, matrix)
            world, error = decode(blob, mesh, matrix)
            files[name] = dict(sha256=sha256(blob).hexdigest(), world_error_m=error)
            for mode, vertices in (("node", world), ("flatten32", world.astype(np.float32))):
                local = (vertices-matrix[:3,3]) @ matrix[:3,:3]
                restored = trimesh.Trimesh(local, mesh.faces, process=False)
                for view in spec["views"]:
                    if name not in [c["file"] for c in view["cases"]]:
                        continue
                    coverage, image = assess(restored, spec, view, centers[view["view_id"]])
                    images[mode, view["view_id"], name] = coverage, image
        results = []
        for view in spec["views"]:
            key = view["view_id"]
            for mode in ("node", "flatten32"):
                reference, base = images[mode,key,view["cases"][0]["file"]]
                for control in view["cases"]:
                    name = control["file"]
                    coverage, image = images[mode,key,name]
                    peak = float(abs(image-base).max())
                    valid = min(reference, coverage) == 1.
                    expected = (True, control["sampled_fraction"]) if mode == "node" else (
                        baked[key,name]["valid"], baked[key,name]["peak"])
                    if (valid, peak) != expected:
                        raise ValueError("Reference replay mismatch")
                    results.append(dict(view=key, file=name, mode=mode, peak=peak,
                                        detected=peak >= spec["minimum_change"] if valid else None))
        cases.append(dict(matrix=matrix.tolist(), files=files, results=results))
    return dict(schema="daedalus.seam_node_transfer.v1", frame_sha256=FRAME, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
