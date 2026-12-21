from itertools import product
import json

import numpy as np
from scipy.spatial.transform import Rotation

from scripts.workcell_probe_stem import ROOT, PARENT, archive, clearance, scene, swept_box


def test_disk_rim_inside_segment_bounds():
    error = np.array([.5, .05, 1.])
    phi = np.linspace(0, 2*np.pi, 17)
    for start in (0, 10, 140):
        low, high = swept_box(40, start, start+10, 2.5, error)
        for t, az in product((start, start+10), phi):
            rim = np.column_stack([3*np.cos(phi), np.full_like(phi,t), 3*np.sin(phi)])
            rot = Rotation.from_euler("yx", [az, np.radians(2.5)]).inv()
            points = rot.apply(rim)
            assert np.all(points+[25,783.25,40]-error >= low-1e-10)
            assert np.all(points+[1125,783.6,40]+error <= high+1e-10)


def test_stem_bounds_and_limiting_source_segment():
    data = json.loads((ROOT/"workcell-web-400-probe-stem.json").read_bytes())
    ball = archive("workcell-web-400-spherical-tip.json", PARENT)
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    sweep = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    tri = scene(ROOT/"complex-workcell-001.glb", sweep["sha256"]["source"])*1000
    r = clearance(tri.min(1), tri.max(1), 40, 2.5, ball["xyz_error_mm"])
    assert r == data["cases"]["source"]["2.5"][7]
    for angles in data["cases"].values():
        for angle, rows in angles.items():
            assert len(rows) == 8
            assert min((r["lower_mm"], i) for i,r in enumerate(rows))[1] == 7
            for row in rows:
                assert len(row["segment_bounds_mm"]) == 15
                assert min(row["segment_bounds_mm"]) == row["lower_mm"] > 10
