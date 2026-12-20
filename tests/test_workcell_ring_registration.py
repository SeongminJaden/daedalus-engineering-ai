import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_ring_registration import ROOT, evaluate, ring_alignments, study, summarize


def test_sample_shift_changes_heights_but_keeps_pivot():
    mesh = trimesh.Trimesh(vertices=[[x, .13*x-.27*z, z] for x in (-.04, .04) for z in (-.04, .04)],
                           faces=[[0, 1, 2], [2, 1, 3]], process=False)
    pivot = np.zeros(3)
    zero = ring_alignments(mesh, mesh, pivot)
    moved = ring_alignments(mesh, mesh, pivot, probe_shift_m=(.0002, -.0001))
    assert moved["pivot_m"] == zero["pivot_m"]
    np.testing.assert_allclose(np.array(moved["heights_y_m"])-zero["heights_y_m"], .000053)
    for fit in moved["fits"]:
        np.testing.assert_allclose(fit["slope_xz"], [.13, -.27])


def test_archive_grid_and_boundary():
    data = json.loads((ROOT/"workcell-ring-registration-v1.json").read_bytes())
    assert data["summary"] == summarize(data["rows"])
    assert len({tuple(r["offset_xz_um"]) for r in data["rows"]}) == 25
    assert data["summary"]["local"]["blocked"] == [10, 10]
    for name, value in data["summary"].items():
        if name.startswith("ring"):
            assert min(value["minimum_um"]) > 315
    assert summarize([dict(margins_um={"test": [0., 1.]})])["test"]["blocked"] == [1, 0]
    with pytest.raises(ValueError):
        study(ROOT/"isolated-bushing-415-source.glb")


def test_flat_control():
    mesh = trimesh.creation.annulus(r_min=.01, r_max=.027, height=.041, sections=32)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
    mesh.apply_translation([0, .7665, 0])
    result = summarize(evaluate(mesh, mesh))
    assert len(result) == 8
    for record in result.values():
        np.testing.assert_allclose(record["minimum_um"], 1e3*(10*np.cos(np.pi/32)-9.6), atol=1e-6)
