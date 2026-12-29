"""Audit the archived ASCII USDZ plate in metres, without a renderer."""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np


def inspect_plate(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with ZipFile(path) as archive:
        geometry, = [p for p in archive.namelist()
                     if p.startswith("geometries/") and p.endswith(".usda")]
        text = archive.read(geometry).decode()

    def array(key):
        raw = text.split(" " + key + " = [", 1)[1].split("]", 1)[0]
        return np.fromstring(raw.replace("(", "").replace(")", ""), sep=",").reshape(-1, 3)

    points = array("points")
    normals = array("normals")
    faces = array("faceVertexIndices").astype(int)
    if points.shape != normals.shape or faces.shape != (536, 3):
        raise ValueError("Expected the archived plate with per-vertex normals")
    top = faces[np.isclose(points[faces, 1], .003, atol=1e-8).all(axis=1)]
    if len(top) != 134:
        raise ValueError("Upper face registration failed")
    n = normals[np.unique(top)]
    cosine = n[:, 1] / np.linalg.norm(n, axis=1)
    angles = np.rad2deg(np.arccos(cosine.clip(-1, 1)))
    return dict(sha256=digest, top_faces=len(top), top_vertices=len(n),
                over_one_degree=int((angles > 1).sum()), max_degrees=float(angles.max()))


if __name__ == "__main__":
    print(json.dumps(inspect_plate(Path(sys.argv[1])), indent=2))
