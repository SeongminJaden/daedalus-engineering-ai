"""Two alternatives in one GLB. Only the second jig accepts the nominal pin pair."""
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    ring = trimesh.creation.annulus(r_min=.0051, r_max=.012, height=.015, sections=128)
    doc, data = parse(trimesh.Scene(ring).export(file_type="glb"))
    doc["nodes"] = [dict(name="datum", mesh=0),
                    dict(name="legacy", mesh=0, translation=[.058, 0, 0]),
                    dict(name="current", mesh=0, translation=[.060, 0, 0])]
    doc["scenes"] = [dict(name="revisionA", nodes=[0, 1]),
                     dict(name="revisionB", nodes=[0, 2])]
    doc["scene"] = 1
    return encode(doc, data)


def measure(points):
    centres = []
    for mask in (points[:, 0] < 30, points[:, 0] >= 30):
        group = points[mask]
        centres.append((group[:, 0].min()+group[:, 0].max())/2)
    return centres


if __name__ == "__main__":
    path = Path("artifacts/beta/jig-revision-001/jig-revision-001.glb")
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
    doc, _ = parse(raw)
    for scene in doc["scenes"]:
        print(scene["name"], [doc["nodes"][i].get("translation", [0])[0]*1000
                              for i in scene["nodes"]])
    if len(sys.argv) == 2:
        with ZipFile(sys.argv[1]) as archive:
            obj, = [n for n in archive.namelist() if n.endswith(".obj")]
            rows = archive.read(obj).splitlines()
        points = np.array([s.split()[1:4] for s in rows if s.startswith(b"v ")], float)*1000
        print("centres (mm)", measure(points))
        np.testing.assert_allclose(measure(points), [0, 60], atol=.0001)
        assert sum(s.startswith(b"f ") for s in rows) == 2048
        for x in (0, 60):
            ring = points[np.abs(points[:, 0]-x) < 20, :2] - [x, 0]
            bore = np.unique(ring[np.linalg.norm(ring, axis=1) < 8], axis=0)
            assert len(bore) == 128
            a = bore[np.argsort(np.arctan2(bore[:, 1], bore[:, 0]))]
            edge = np.roll(a, -1, axis=0) - a
            for offset in (0, 2):
                p = a - [offset, 0]
                gap = ((p[:, 0]*edge[:, 1]-p[:, 1]*edge[:, 0])
                       / np.linalg.norm(edge, axis=1)).min() - 5
                print(x, offset, gap)
                assert (gap > 0) == (offset == 0)
