"""Coordinate-based sections of closed profiles and clipped surface traces."""
import io

import numpy as np
import pytest
import trimesh

from core.section_clearance import measure
from scripts.prepare_complex_workcell import workcell


ROLLERS = dict(plane="z", at=-.20, project="x", window=[-.03, 1.18, .75, .81])
CABLES = dict(plane="x", at=.575, project="z", window=[.03, .11, .743, .775])


def round_trip(scene):
    return trimesh.load_scene(io.BytesIO(scene.export(file_type="glb")),
                              file_type="glb", process=False)


def test_workcell_missing_roller_and_displaced_cable():
    # A small plate surrogate lies outside both measurement windows.
    scene = workcell(trimesh.creation.box(extents=[.1, .1, .0001]))
    source = round_trip(scene)
    for config, count, width, gap in ((ROLLERS, 24, .04, .01), (CABLES, 8, .006, .003)):
        record = measure(source, **config)
        assert record["interval_count"] == count
        np.testing.assert_allclose(record["widths_m"], [width] * count, atol=1e-7)
        np.testing.assert_allclose(record["gaps_m"], [gap] * (count - 1), atol=1e-7)

    scene.delete_geometry("roller-04")
    scene.geometry["cable-3"].apply_translation([0, 0, .002])
    # Collapse all meshes to one to remove any ability to use component names.
    damaged = round_trip(trimesh.Scene(scene.to_mesh()))
    rollers = measure(damaged, **ROLLERS)
    assert rollers["interval_count"] == 23
    assert rollers["gaps_m"][3] == pytest.approx(.06, abs=1e-7)
    cables = measure(damaged, **CABLES)
    assert cables["interval_count"] == 8
    assert cables["minimum_gap_m"] == pytest.approx(.001, abs=1e-7)
    assert max(cables["gaps_m"]) == pytest.approx(.005, abs=1e-7)


def test_clips_diagonal_crossing_with_both_endpoints_outside_window():
    # z=0 intersects this triangle along the line from (0,0) to (4,4).
    triangle = trimesh.Trimesh([[0, 0, -1], [0, 0, 1], [8, 8, 1]], [[0, 1, 2]])
    scene = trimesh.Scene(triangle)
    record = measure(scene, plane="z", at=0, project="x", window=[1.5, 6, 1, 3])
    assert record["projected_intervals_m"] == [[1.5, 3.]]
    assert record["minimum_gap_m"] is None


def test_instance_transforms_and_empty_station():
    scene = trimesh.Scene()
    scene.add_geometry(trimesh.creation.box(), geom_name="shared", node_name="first")
    scene.graph.update(frame_to="another", geometry="shared", translation=[2, 0, 0])
    record = measure(scene, plane="y", at=0, project="x", window=[-1, 3, -1, 1])
    assert record["gaps_m"] == [1.]
    empty = measure(scene, plane="y", at=1, project="x", window=[-1, 3, -1, 1])
    assert empty["interval_count"] == 0
    assert empty["minimum_gap_m"] is None


@pytest.mark.parametrize("override", [dict(project="z"), dict(at=np.nan),
                                      dict(window=[1, 0, 0, 1]), dict(tolerance=-1)])
def test_invalid_measurement_rejected(override):
    with pytest.raises(ValueError):
        measure(trimesh.Scene(trimesh.creation.box()), **(ROLLERS | override))
