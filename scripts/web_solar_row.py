"""Two solar rows with the same 20 mm slots, one using strip connectors."""

import sys
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode

COUNT = 24


def build():
    tilt = np.deg2rad(25)
    points, strip, faces = [], [], []
    for panel in range(COUNT):
        a = len(points)
        for x in (panel * 1.02, panel * 1.02 + 1):
            for t in (1, -1):
                points.append([x, t * np.cos(tilt), t * np.sin(tilt)])
        if strip:
            strip.extend([a - 1, a])
        strip.extend(range(a, a + 4))
        faces.extend([a, a + 1, a + 2, a + 2, a + 1, a + 3])
    pos = np.asarray(points, "<f4")
    data = bytearray(pos.tobytes())
    views = [{"buffer": 0, "byteLength": len(data), "target": 34962}]
    accessors = [
        {
            "bufferView": 0,
            "componentType": 5126,
            "type": "VEC3",
            "count": len(pos),
            "min": pos.min(0).tolist(),
            "max": pos.max(0).tolist(),
        }
    ]
    meshes = []
    for i, indices in enumerate((strip, faces), 1):
        values = np.asarray(indices, "<u2")
        views.append(
            {
                "buffer": 0,
                "byteOffset": len(data),
                "byteLength": values.nbytes,
                "target": 34963,
            }
        )
        accessors.append(
            {
                "bufferView": i,
                "componentType": 5123,
                "type": "SCALAR",
                "count": len(values),
            }
        )
        meshes.append(
            {
                "primitives": [
                    {
                        "mode": 5 if i == 1 else 4,
                        "attributes": {"POSITION": 0},
                        "indices": i,
                    }
                ]
            }
        )
        data.extend(values.tobytes())
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [
            {"name": "strip", "mesh": 0},
            {"name": "list", "mesh": 1, "translation": [0, 3, 0]},
        ],
        "meshes": meshes,
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    return encode(doc, bytes(data))


def check(path):
    """Measure vertex connectivity before and after removing exact zero-area facets."""
    mesh = trimesh.load_mesh(path, process=False)
    rows = []
    for high in (False, True):
        row = mesh.copy()
        row.update_faces((row.triangles_center[:, 2] > 1500) == high)
        row.remove_unreferenced_vertices()
        row.merge_vertices()
        before = row.body_count
        keep = row.area_faces > 0
        row.update_faces(keep)
        row.remove_unreferenced_vertices()
        print(
            "list" if high else "strip",
            "zero area",
            int((~keep).sum()),
            "bodies",
            before,
            "to",
            row.body_count,
        )
        assert row.body_count == COUNT and len(row.faces) == 2 * COUNT
        bounds = sorted(
            (part.bounds[:, 0] for part in row.split(only_watertight=False)),
            key=lambda b: b[0],
        )
        left, right = np.asarray(bounds).T
        np.testing.assert_allclose(left[1:] - right[:-1], 20, atol=0.003, rtol=0)
        triangles = row.triangles.copy()
        if high:
            triangles[:, :, 2] -= 3000
        rows.append(triangles)
    # Strip expansion may rotate the first corner without changing winding.
    errors = [
        np.max(abs(rows[0] - np.roll(rows[1], i, axis=1)), axis=(1, 2))
        for i in range(3)
    ]
    assert np.min(errors, axis=0).max() < 0.003


if __name__ == "__main__":
    path = Path("artifacts/beta/solar-row-001/solar-row-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        with path.open("xb") as output:
            output.write(raw)
    assert path.read_bytes() == raw
    if len(sys.argv) == 2:
        check(sys.argv[1])
