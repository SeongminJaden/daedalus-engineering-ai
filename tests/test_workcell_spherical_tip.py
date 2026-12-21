from itertools import product
import json

import numpy as np
import pytest

from scripts.workcell_spherical_tip import ROOT, RADIUS, classify, lower_gap, scene, archive, PARENT


def test_subdivision_and_bound():
    tri = np.array([[[0., 20., 0.], [0., 0., 20.], [1., 0., 20.]]])
    assert lower_gap(tri, np.zeros(3), np.zeros(3)) <= np.sqrt(200)-RADIUS
    assert lower_gap(tri+30, np.zeros(3), np.zeros(3)) > 0


def test_archive_contact_vertices_and_source_lanes():
    d = json.loads((ROOT/"workcell-web-400-spherical-tip.json").read_bytes())
    tilt = archive("workcell-web-400-cable-tilt.json", PARENT)
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    base = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    tri = scene(ROOT/"complex-workcell-001.glb", base["sha256"]["source"])*1000
    vertices = tri.reshape(-1, 3)
    vertices = vertices[(vertices[:, 0] >= 25) & (vertices[:, 0] <= 1125)]
    errors = np.array(list(product((-1, 1), repeat=3)))*d["xyz_error_mm"]
    for model, cases in d["cases"].items():
        for clearance, rows in cases.items():
            for i, row in enumerate(rows):
                z = 103-9*i
                if model == "source":
                    assert row == classify(tri, vertices, z, int(clearance), abs(errors[0]))
                if row["status"] == "contact":
                    x, y, _ = row["vertex_mm"]
                    centers = errors+[x, 770+int(clearance)/1000+RADIUS, z]
                    worst = np.linalg.norm(centers-row["vertex_mm"], axis=1).max()-RADIUS
                    assert worst < 0 and worst == pytest.approx(row["upper_mm"])
        assert all(r["status"] == "contact" for r in cases["-250"])
    assert all(r["status"] == "clear" for r in d["cases"]["source"]["100"])
    export = d["cases"]["export"]
    assert [i for i,r in enumerate(export["100"]) if r["status"] != "clear"] == [2]
    assert export["100"][2]["status"] == "contact"
    assert sum(r["status"] == "unresolved" for r in export["-100"]) == 6
