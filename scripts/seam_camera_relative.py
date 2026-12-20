"""Measure camera-relative rounding order on the serialized node controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_node_transfer import ROOT, PARENT, PIN, assess, checked, decode, encode, load_bundle

NODE = "5efa9b2647b408a3667e0ac394c1acf7dc669bd3020e259a9b3b9ac95d2ee61b"


def offsets(world, origin):
    rounded = world.astype(np.float32)
    camera = origin.astype(np.float32)
    return {"relative_first": (world-origin).astype(np.float32),
            "vertices_first": rounded-origin,
            "camera_first": world-camera,
            "both_first": rounded-camera}


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    if poses["manifest_sha256"] != PIN:
        raise ValueError("Unexpected poses")
    centers = {p["view"]: p["center_xz_m"] for p in poses["poses"]}
    spec, meshes = load_bundle(directory)
    cases = []
    for case in prior["cases"]:
        matrix = np.array(case["matrix"])
        rotation, translation = matrix[:3,:3], matrix[:3,3]
        worlds = {}
        for name, mesh in meshes.items():
            blob = encode(mesh, matrix)
            if sha256(blob).hexdigest() != case["files"][name]["sha256"]:
                raise ValueError("Changed node GLB")
            worlds[name], _ = decode(blob, mesh, matrix)
        collapsed = {}
        for view in spec["views"]:
            zero, _, gap = (worlds[c["file"]] for c in view["cases"])
            changed = np.flatnonzero((zero != gap).any(axis=1))
            if len(changed) != 3:
                raise ValueError("Expected one independently displaced triangle")
            equal = (zero[changed].astype(np.float32) == gap[changed].astype(np.float32)).all(axis=1)
            collapsed[str(view["face"])] = equal.tolist()
        rows = []
        for view in spec["views"]:
            key = view["view_id"]
            x, z = view["camera_center_xz_m"]
            local = np.array([x, view["plane_y_m"], z])
            origin = rotation @ local + translation
            baselines = {}
            for control in view["cases"]:
                name = control["file"]
                for mode, delta in offsets(worlds[name], origin).items():
                    vertices = delta @ rotation + local
                    mesh = trimesh.Trimesh(vertices, meshes[name].faces, process=False)
                    coverage, image = assess(mesh, spec, view, centers[key])
                    ref, original = baselines.setdefault(mode, (coverage, image))
                    valid = min(coverage, ref) == 1.
                    peak = float(abs(image-original).max())
                    rows.append(dict(view=key, file=name, mode=mode, valid=valid, peak=peak,
                                     expected=control["detected"], peak_error=peak-control["sampled_fraction"],
                                     detected=peak >= spec["minimum_change"] if valid else None))
        cases.append(dict(translation_m=translation.tolist(), coincident_vertices=collapsed, results=rows))
    return dict(schema="daedalus.seam_camera_relative.v1", node_sha256=NODE, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
