import json

import pytest
import trimesh

from scripts.workcell_parent_merged import CONTROL, components, study


def test_merged_fixed_axes_against_separate_instances():
    report = study()
    archive = json.loads(CONTROL.with_name("workcell-parent-merged-v1.json").read_bytes())
    separate = json.loads(CONTROL.with_name("workcell-parent-registration-v1.json").read_bytes())
    assert report["source_sha256"] == archive["source_sha256"] == separate["source_sha256"]
    for row, expected, baseline in zip(report["results"], archive["results"], separate["results"], strict=True):
        assert row["registered"] == 36 and row["triangles"] == 110592
        assert row["blocked"] == expected["blocked"] == baseline["blocked"]
        assert row["minimum_clearance_um"] == pytest.approx(expected["minimum_clearance_um"], abs=1e-6)
        assert abs(row["minimum_clearance_um"] - baseline["minimum_clearance_um"]) < .02


def test_open_missing_and_bridged_meshes_rejected_without_repair():
    mesh, = trimesh.load_scene(CONTROL, process=False).geometry.values()
    first = mesh.bounds.mean(axis=0)
    offset = [.07, 0, 0]
    reference = {"one": first, "two": first + offset}
    with pytest.raises(ValueError, match="count"):
        components(mesh, reference)
    pair = trimesh.util.concatenate([mesh, mesh.copy().apply_translation(offset)])
    assert len(components(pair, reference)) == 2
    open_pair = pair.copy()
    open_pair.faces = pair.faces[:-1]
    with pytest.raises(ValueError, match="Open"):
        components(open_pair, reference)
    pair.faces = list(pair.faces) + [[0, 1, len(mesh.vertices)]]
    with pytest.raises(ValueError, match="Open"):
        components(pair, reference)
