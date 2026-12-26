import json
import os
from pathlib import Path

import numpy as np
import pytest

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.check_workcell_motion_silhouette import GRID, TIMES, VIEWS, audit, hits, silhouette_rays


def test_batched_hits_match_independent_scalar_intersections():
    triangles = np.array([[[-1,-1,2],[1,-1,2],[0,1,2]],
                          [[-1,-1,1],[0,1,1],[1,-1,1]],
                          [[0,0,0],[0,0,0],[0,0,0]]], dtype=float)
    rays = np.array([[0,0,1],[2,0,1],[-.2,0,1]], dtype=float)
    rays /= np.linalg.norm(rays, axis=1)[:,None]
    expected = [first_hit(triangles, [0,0,0], ray) for ray in rays]
    assert np.allclose(hits(triangles, [0,0,0], rays), expected)
    with pytest.raises(ValueError):
        hits(triangles, [0,0,0], [[0,0,2]])


def test_silhouette_can_be_partly_occluded():
    target = np.array([[[-1,-1,2],[1,-1,2],[1,1,2]], [[-1,-1,2],[1,1,2],[-1,1,2]]])
    blocker = np.array([[[-1,-1,1],[0,-1,1],[0,1,1]], [[-1,-1,1],[0,1,1],[-1,1,1]]])
    rays = silhouette_rays(target, [0,0,0], grid=6)
    distance = hits(target, [0,0,0], rays)
    covered = hits(blocker, [0,0,0], rays) < distance
    assert np.isfinite(distance).all() and 0 < covered.sum() < len(rays)


def test_registered_coverage_counts():
    path = os.getenv("MOTION_COVERAGE_REPORT")
    report = json.loads(Path(path).read_text()) if path else audit()
    assert report["grid"] == GRID
    assert len(report["rows"]) == len(VIEWS)*len(TIMES)*2
    for row in report["rows"]:
        assert 0 < row["target_samples"] <= GRID**2
        assert row["visible_samples"] + row["occluded_samples"] == row["target_samples"]
    assert any(0 < r["visible_samples"] < r["target_samples"] for r in report["rows"])
