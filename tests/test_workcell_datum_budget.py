import json

import numpy as np
import pytest

from scripts.workcell_datum_budget import envelope, study
from scripts.workcell_ring_center import ROOT, CONTACT_SHA256, approach, load, planes, read


def test_stationary_maximum_inside_interval():
    normals = np.array([[1.,0.]])
    arm = np.array([1.,.01])
    gap, angle, shift = envelope(normals, np.array([.01]), np.zeros(2), arm, .02, 1e-6)
    assert angle == pytest.approx(-np.arctan(.01))
    assert gap == pytest.approx(19e-6 - (np.linalg.norm(arm)-1))
    np.testing.assert_allclose(shift,[1e-6,0])
    with pytest.raises(ValueError):
        envelope(normals,np.array([.01]),np.zeros(2),arm,-1,0)


def test_witnesses_against_triangle_sweep():
    d = study()
    assert d == json.loads((ROOT/"workcell-datum-budget-400.json").read_bytes())
    scene = load(read("complex-workcell-001.glb",d["source_sha256"]))
    contacts = json.loads(read("workcell-bore-contacts-v1.json",CONTACT_SHA256))
    layer = load(read("workcell-bushing-collision-v1.glb",contacts["collision_sha256"]))
    mesh = next(iter(layer.geometry.values()))
    origin, normals, support = planes(mesh)
    names = sorted(layer.graph.nodes_geometry)
    p = np.array([scene.geometry[k].bounds.mean(axis=0)[[0,2]] for k in names])
    for r in d["rows"]:
        i = names.index(r["name"])
        pivot = p.mean(axis=0) if r["scope"]=="cell" else p.reshape(4,9,2)[i//9].mean(axis=0)
        t = r["yaw_rad"]
        assert abs(t)<=d["yaw_limit_rad"]
        assert np.linalg.norm(r["shift_m"]) == pytest.approx(d["translation_limit_m"])
        c, s = np.cos(t), np.sin(t)
        target = pivot + np.array([[c,-s],[s,c]])@(p[i]-pivot) + r["shift_m"]
        offset = target-layer.graph[names[i]][0][[0,2],3]-origin
        assert (min(support-normals@offset)-.00998)*1e6 == pytest.approx(r["gap_um"],abs=1e-8)
        assert (approach(mesh,offset) is None) == (r["gap_um"]>0)
    assert [sum(r["gap_um"]>0 for r in d["rows"] if r["scope"]==k) for k in ("cell","tray")] == [6,36]
