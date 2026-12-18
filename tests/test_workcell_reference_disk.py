import json

import numpy as np
import pytest

from scripts.workcell_reference_disk import ROOT, extremes, study


def test_bisector_inside_outside_and_coincident():
    points = np.array([[3., 4.], [-3., 4.]])
    assert extremes(points, 2.) == pytest.approx((np.sqrt(13), 7.))
    assert extremes(points, 6.) == pytest.approx((3., 11.))
    assert extremes(np.array([[3., 4.]]*2), 2.) == pytest.approx((3., 7.))
    with pytest.raises(ValueError):
        extremes(points, -1.)


def test_boundary_grid_and_interior_samples():
    rng = np.random.default_rng(42)
    angles = np.arange(8192)*2*np.pi/8192
    boundary = np.column_stack((np.cos(angles), np.sin(angles)))
    samples = np.vstack([boundary, boundary*rng.random((len(angles),1))])
    for points in rng.normal(size=(25,2,2))*2:
        low, high = extremes(points, 1.)
        distances = np.linalg.norm(samples[:,None]-points, axis=2).max(axis=1)
        assert low <= distances.min()+1e-12 <= low+.05
        assert high == pytest.approx(distances.max(), abs=1e-6)


def test_guarantees_are_subsets_of_central_decisions():
    identity = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert identity["source"] == identity["visual"]
    assert len(identity["shared_shift"][2]["unresolved"]) == 20
    report = json.loads((ROOT/"workcell-reference-disk-v1.json").read_bytes())
    central = json.loads((ROOT/"workcell-reference-check-v1.json").read_bytes())
    assert report["visual_sha256"] == central["visual_sha256"]
    for name in ("source", "visual", "shared_shift"):
        for disk, fixed in zip(report[name], central[name], strict=True):
            assert disk["radius_um"] == fixed["uncertainty_um"]
            assert set(disk["always_clear"]) <= set(fixed["both_clear"])
            assert set(disk["always_blocked"]) <= set(fixed["either_blocked"])
            assert len(set(disk["always_clear"]+disk["always_blocked"]+disk["unresolved"])) == 20
