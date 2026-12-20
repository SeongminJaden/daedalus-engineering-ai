from io import BytesIO
import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_parent_isolation import CONTROL, active, manifest, measure, study, variant


def test_one_blocked_bore_despite_positive_average():
    report = study()
    archive = json.loads(CONTROL.with_name("workcell-parent-isolation-v1.json").read_bytes())
    assert report["source_sha256"] == archive["source_sha256"]
    assert report["placements"] == 36
    clean, shifted, reordered = report["results"]
    assert clean["blocked"] == [] and clean["target_clearance_um"] > 396
    for row in [shifted, reordered]:
        assert row["blocked"] == ["bushing-1-7"]
        assert row["mean_clearance_um"] > 383
        assert row["target_clearance_um"] < -102
        assert row["max_origin_error_um"] == row["max_other_change_um"] == 0
        assert row["mesh_references"] == 2
    for actual, expected in zip(report["results"], archive["results"], strict=True):
        assert actual["target_clearance_um"] == pytest.approx(expected["target_clearance_um"], abs=1e-6)
    assert shifted["candidate_sha256"] != reordered["candidate_sha256"]
    assert shifted["target_clearance_um"] == pytest.approx(reordered["target_clearance_um"])


def test_reordered_geometry_and_alternate_location():
    source = trimesh.load_scene(CONTROL, process=False)
    mesh, = source.geometry.values()
    target = "bushing-0-0"
    blob = variant(source, target, -500, True)
    saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    changed = saved.geometry[saved.graph[target][1]]
    np.testing.assert_array_equal(changed.faces, len(mesh.vertices)-1-mesh.faces[::-1])
    values, _ = measure(blob, active(manifest(CONTROL.read_bytes())), mesh.bounds.mean(axis=0))
    assert [k for k, v in values.items() if v <= 0] == [target]
