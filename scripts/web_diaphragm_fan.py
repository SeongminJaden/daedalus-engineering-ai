"""Compare a crowned diaphragm encoded as an indexed fan and a triangle list."""

import sys
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode


def build():
    n = 96
    a = 2 * np.pi * np.arange(n) / n
    rim = np.column_stack([0.024 * np.cos(a), 0.024 * np.sin(a), np.zeros(n)])
    points = np.vstack([rim, [0.003, 0, 0.004]]).astype("<f4")
    # Shuffle storage so neither the hub nor the traversal follows memory order.
    order = np.arange(n + 1) * 37 % (n + 1)
    points = points[order]
    fan = np.argsort(order)[np.r_[n, 0:n, 0]].astype("<u2")
    faces = np.column_stack([np.full(n, fan[0]), fan[1:-1], fan[2:]]).astype("<u2")
    assert fan[0] != 0 and len(set(fan)) == n + 1
    data = points.tobytes() + fan.tobytes() + faces.tobytes()
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [
            {"name": name, "mesh": i, "translation": [x, 0, 0]}
            for i, (name, x) in enumerate([("fan", -0.03), ("control", 0.03)])
        ],
        "meshes": [
            {
                "primitives": [
                    {"mode": mode, "attributes": {"POSITION": 0}, "indices": i + 1}
                ]
            }
            for i, mode in enumerate([6, 4])
        ],
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": [
            {"buffer": 0, "byteLength": points.nbytes, "target": 34962},
            {
                "buffer": 0,
                "byteOffset": points.nbytes,
                "byteLength": fan.nbytes,
                "target": 34963,
            },
            {
                "buffer": 0,
                "byteOffset": points.nbytes + fan.nbytes,
                "byteLength": faces.nbytes,
                "target": 34963,
            },
        ],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "type": "VEC3",
                "count": len(points),
                "min": points.min(0).tolist(),
                "max": points.max(0).tolist(),
            },
            *[
                {
                    "bufferView": i + 1,
                    "componentType": 5123,
                    "type": "SCALAR",
                    "count": x.size,
                }
                for i, x in enumerate([fan, faces])
            ],
        ],
    }
    return encode(doc, data), points[faces].astype(float) * 1000


def measure(t):
    a, b, c = t.transpose(1, 0, 2)
    areas = np.cross(b - a, c - a)[:, 2] / 2
    assert len(t) == 96 and np.all(areas > 0)
    np.testing.assert_allclose(areas.sum(), 48 * 24**2 * np.sin(np.pi / 48), rtol=1e-6)
    peak = np.argmax(t[:, :, 2], axis=1)
    hubs = t[np.arange(len(t)), peak]
    np.testing.assert_allclose(hubs, np.tile([3, 0, 4], (96, 1)), atol=1e-5)
    return areas.sum(), areas @ t[:, :, 2].mean(axis=1)


# Compare sorted rim endpoints by cyclically placing the hub first.
def canonical(tri):
    i = np.argmax(tri[:, :, 2], axis=1)
    rows = tri[np.arange(len(tri))[:, None], (i[:, None] + np.arange(3)) % 3]
    angles = np.arctan2(rows[:, 1, 1], rows[:, 1, 0])
    return rows[np.argsort((angles + 0.01) % (2 * np.pi))]


if __name__ == "__main__":
    raw, source = build()
    print("Source area and enclosed volume against Z=0:", measure(source))
    p = Path("artifacts/beta/diaphragm-fan-001/diaphragm-fan-001.glb")
    p.parent.mkdir(exist_ok=True, parents=True)
    if not p.exists():
        p.write_bytes(raw)
    assert p.read_bytes() == raw
    if len(sys.argv) > 1:
        t = (
            trimesh.load_mesh(sys.argv[1], process=False)
            .triangles[:, :, [0, 2, 1]]
            .copy()
        )
        t[:, :, 2] *= -1
        assert len(t) == 192
        for x in [-30, 30]:
            part = t[t[:, :, 0].mean(axis=1) * x > 0] - [x, 0, 0]
            print(x, measure(part))

            error = np.max(np.abs(canonical(part) - canonical(source)))
            print("Max coordinate error (mm)", error)
            assert error < 1e-5
