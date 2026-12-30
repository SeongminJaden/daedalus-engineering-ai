"""Compare the two position norms for the archived Desktop surface delivery."""
import argparse
from hashlib import sha256
from pathlib import Path

import DracoPy
import numpy as np
from scipy.spatial import cKDTree
import trimesh

from scripts.prepare_animated_slide import parse


def compare(master, delivery):
    if sha256(master.read_bytes()).hexdigest() != "9831f42d8be83a84d47edbaf47ef892d34d463248de0df9426e66ca5fb20ddbc":
        raise ValueError("Expected the uncompressed process GLB")
    blob = delivery.read_bytes()
    if sha256(blob).hexdigest() != "2d8d286f589b254147412a01dad70b17cb482c04fe39da243b3e9cf8137b8bdd":
        raise ValueError("Expected the delivered surface GLB")
    raw = trimesh.load_mesh(master, process=False)
    doc, data = parse(blob)
    ext = doc["meshes"][0]["primitives"][0]["extensions"]["KHR_draco_mesh_compression"]
    view = doc["bufferViews"][ext["bufferView"]]
    start = view.get("byteOffset", 0)
    decoded = DracoPy.decode(data[start:start + view["byteLength"]])
    xyz = decoded.points.astype(float)
    _, indices = cKDTree(raw.vertices).query(xyz)
    _, reverse = cKDTree(xyz).query(raw.vertices)
    if len(indices) != len(reverse) or not np.array_equal(reverse[indices], np.arange(len(xyz))):
        raise ValueError("No reciprocal vertex correspondence")

    def triangles(faces):
        return sorted(map(tuple, np.sort(faces, axis=1)))

    if triangles(indices[decoded.faces]) != triangles(raw.faces):
        raise ValueError("Triangle connectivity changed")
    delta = (xyz - raw.vertices[indices]) * 1e6
    lengths = np.linalg.norm(delta, axis=1)
    print("Vertices, faces:", len(xyz), len(raw.faces))
    print("Maximum absolute XYZ components (um):", np.abs(delta).max(axis=0))
    print("Maximum Euclidean displacement (um):", lengths.max())
    print("Euclidean distances above 30.55 um:", np.count_nonzero(lengths > 30.55))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("delivery", type=Path)
    args = parser.parse_args()
    compare(args.master, args.delivery)
