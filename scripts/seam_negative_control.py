"""Compare a separately serialized edge subdivision with the original zero-opening mesh."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_camera_relative import NODE, PARENT, ROOT, assess, checked, decode, encode, load_bundle, offsets
from scripts.seam_control_gate import SOURCE, classify

GATE = "a0787cd58d695512a75ec8e10d618d603dde386318c992bd68b7032134b18682"


def subdivide(mesh):
    a, b, c = mesh.faces[0]
    middle = (mesh.vertices[a]+mesh.vertices[b]) / 2
    n = len(mesh.vertices)
    vertices = np.vstack((mesh.vertices, middle))
    faces = np.vstack((mesh.faces[1:], [a,n,c], [n,b,c]))
    return trimesh.Trimesh(vertices, faces, process=False)


def study(directory):
    gate = json.loads(checked(ROOT / "workcell-seam-control-gate-v1.json", GATE))
    prior = json.loads(checked(ROOT / "workcell-seam-camera-relative-v1.json", SOURCE))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    centers = {p["view"]: p["center_xz_m"] for p in poses["poses"]}
    spec, meshes = load_bundle(directory)
    records, hashes = [], {}
    for node, case in zip(nodes["cases"], prior["cases"], strict=True):
        matrix = np.array(node["matrix"])
        rotation, translation = matrix[:3,:3], matrix[:3,3]
        if translation.tolist() != case["translation_m"]:
            raise ValueError("Mismatched frame")
        archive = {(r["view"],r["mode"],r["file"]):r for r in case["results"]}
        for view in spec["views"]:
            key = view["view_id"]
            zero, candidate, positive = (c["file"] for c in view["cases"])
            x,z = view["camera_center_xz_m"]
            local = np.array([x,view["plane_y_m"],z])
            origin = rotation @ local + translation
            baseline = {}
            for split in (False, True):
                mesh = subdivide(meshes[zero]) if split else meshes[zero]
                blob = encode(mesh, matrix)
                digest = sha256(blob).hexdigest()
                matches_source = digest == node["files"][zero]["sha256"]
                if matches_source != (not split):
                    raise ValueError("Unexpected zero-control identity")
                if split:
                    hashes[f"{translation[0]}/{zero}"] = digest
                rounded = trimesh.Trimesh(mesh.vertices.astype(np.float32), mesh.faces, process=False)
                world, _ = decode(blob, rounded, matrix)
                for mode, delta in offsets(world, origin).items():
                    restored = trimesh.Trimesh(delta @ rotation + local, mesh.faces, process=False)
                    coverage, image = assess(restored, spec, view, centers[key])
                    if not split:
                        baseline[mode] = coverage, image
                        continue
                    ref, original = baseline[mode]
                    negative = dict(view=key, mode=mode, valid=min(ref,coverage)==1.,
                                    peak=float(abs(image-original).max()))
                    status, hit = classify(negative, archive[key,mode,positive],
                                           archive[key,mode,candidate], spec["minimum_change"])
                    signal = archive[key,mode,positive]
                    records.append(dict(**negative, translation_m=translation.tolist(), status=status,
                                        positive_missed=signal["valid"] and signal["peak"] < spec["minimum_change"],
                                        detected=hit))
    if len(records) != len(gate["results"]):
        raise ValueError("Incomplete control roster")
    return dict(schema="daedalus.seam_negative_control.v1", gate_sha256=GATE, node_sha256=NODE,
                split_files=hashes, counts=dict(Counter(r["status"] for r in records)), results=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
