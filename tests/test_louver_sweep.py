import io
import json
from zipfile import ZipFile

import numpy as np
import pytest
import trimesh

from scripts.louver_sweep import ROOT, archive, evaluate, projections
from scripts.evaluate_app_louver import section


def fixture():
    with ZipFile(ROOT / "app-workcell-001.zip") as inputs:
        return inputs.read("louver-8.glb")


def test_reference_and_archived_web():
    ref = json.loads((ROOT / "louver-sweep-350-v1.json").read_bytes())
    assert evaluate(fixture()) == ref["source"]
    assert ref["source"]["slots"] == ref["returned"]["slots"]
    for slot in ref["source"]["slots"]:
        assert slot["clear"]
        assert slot["lateral_margin_mm"] == pytest.approx(.25, abs=2e-6)
    with pytest.raises(ValueError, match="returned"):
        archive(fixture(), fixture())


@pytest.mark.parametrize("z, blocked", [(0., [0]), (.045, [])])
def test_off_center_tab(z, blocked):
    source = fixture()
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb")
    tab = trimesh.creation.box(extents=(.0006, .004, .004))
    tab.apply_translation([.0007, .180, z])
    scene.add_geometry(tab)
    altered = scene.export(file_type="glb")
    assert section(source, 0.)["projected_intervals_m"] == section(altered, 0.)["projected_intervals_m"]
    slots = evaluate(altered)["slots"]
    assert [s["slot"] for s in slots if not s["clear"]] == blocked
    if blocked:
        assert slots[0]["lateral_margin_mm"] == pytest.approx(-.25, abs=1e-6)


def test_intersection_without_a_vertex_in_band():
    triangle = np.array([[[0., 0., -.08], [.008, 0., .08], [.008, .01, .08]]])
    np.testing.assert_allclose(projections(triangle), [[.002, .006]])
    with pytest.raises(ValueError):
        projections(triangle + [0., 0., 1.])
