import json
import os
from pathlib import Path

import numpy as np
import pytest

from scripts.check_workcell_full_depth_gauge import audit, closest_surface
from scripts.select_clearance_mesh import minimum_radius


def test_projected_triangle_interior_and_edges():
    crossing = np.array([[[ -1, 2, -1], [1, 4, -1], [0, 6, 1]]], dtype=float)
    radius, face, point = closest_surface(crossing, [0, 0])
    assert radius == 0 and face == 0
    assert np.allclose(np.array(point)[[0, 2]], [0, 0])
    outside = np.array([[[1, 0, 0], [1, 1, 2], [3, 2, 0]]], dtype=float)
    radius, face, point = closest_surface(outside, [0, 0])
    assert radius == pytest.approx(1) and face == 0
    assert np.linalg.norm(np.array(point)[[0, 2]]) == pytest.approx(radius)


def test_matches_independent_projected_distance():
    rng = np.random.default_rng(17)
    triangles = rng.normal(size=(100, 3, 3))
    triangles[:, :, 0] += 4
    radius, face, point = closest_surface(triangles, [0, 0])
    assert radius == pytest.approx(minimum_radius(triangles[:, :, [0, 2]]))
    assert np.linalg.norm(np.array(point)[[0, 2]]) == pytest.approx(radius)
    assert 0 <= face < len(triangles)
    with pytest.raises(ValueError):
        closest_surface(np.empty((0, 3, 3)), [0, 0])


def test_registered_gauge():
    path = os.getenv("FULL_DEPTH_GAUGE_REPORT")
    report = json.loads(Path(path).read_text()) if path else audit()
    assert len(report["rows"]) == 36
    for row in report["rows"]:
        for value in row["candidates"].values():
            assert value is not None and value["face_index"] >= 0
            axis = np.array(row["axis_xz_m"])
            radius = np.linalg.norm(np.array(value["witness_m"])[[0, 2]]-axis)
            assert (radius-report["radius_m"])*1e6 == pytest.approx(value["clearance_um"], abs=1e-7)
    assert report["summary"]["source"]["minimum_um"] > 0


def test_static_return_identity_and_animation_rejection():
    from scripts.check_workcell_full_depth_gauge import SOURCE, source_bytes
    from scripts.prepare_complex_workcell_motion import build

    report = audit(source_bytes(SOURCE))
    assert report["summary"]["returned"]["sign_changes"] == 0
    assert report["summary"]["returned"]["minimum_um"] == report["summary"]["source"]["minimum_um"]
    with pytest.raises(ValueError, match="static GLB"):
        audit(build()[0])
