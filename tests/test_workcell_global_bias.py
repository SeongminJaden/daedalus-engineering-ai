import json

import numpy as np
import pytest

from scripts.workcell_tray_bias import ROOT, sweep


def test_opposed_half_planes_have_no_shared_blocking_direction():
    planes = np.array([[1., 0.], [-1., 0.]])
    slack = np.array([[.5, 2.], [2., .5]])
    r = sweep(slack, planes, 1., angular=True)
    assert r["worst_clear"] == 1 and r["best_clear"] == 2
    assert r["direction_fractions"] == pytest.approx({"1":2/3, "2":1/3}, abs=1e-8)


def test_circular_sweep_matches_uniform_grid():
    angles = np.arange(65536)*2*np.pi/65536
    directions = np.stack((np.cos(angles), np.sin(angles)))
    normals = np.array([[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]])
    slack = np.array([[2.,3.,4.,6.], [7.,4.,5.,3.], [6.,7.,7.,6.]])
    r = sweep(slack, normals, 5., angular=True)
    counts = ((5*normals@directions)[None,:,:] < slack[:,:,None]-1e-9).all(axis=1).sum(axis=0)
    for i in range(len(slack)+1):
        assert r["direction_fractions"].get(str(i),0.) == pytest.approx(np.mean(counts==i), abs=.0002)


def test_global_worst_compared_with_independent_trays():
    old, new = [json.loads((ROOT/f"workcell-{name}-bias-v1.json").read_bytes()) for name in ("tray","global")]
    for key in ("trays","visual_sha256","collision_sha256","source_sha256","diameter_mm"):
        assert old[key] == new[key]
    for i, r in enumerate(new["global_sweeps"]):
        local = [t["sweeps"][i] for t in new["trays"]]
        assert r["guaranteed_clear"] == sum(s["guaranteed_clear"] for s in local)
        assert r["worst_clear"] - sum(s["worst_clear"] for s in local) == [0,0,1,1][i]
        assert sum(r["direction_fractions"].values()) == pytest.approx(1)
