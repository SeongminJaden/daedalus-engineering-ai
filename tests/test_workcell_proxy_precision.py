import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_proxy_precision import ROOT, bushings, guided_margin_um, round_trip, study


def test_local_roundtrip_retains_small_float32_changes():
    scene = trimesh.load_scene(ROOT/"workcell-bushing-collision-v1.glb", process=False)
    shifts = round_trip(scene, 0)
    name = "bushing-1-7"
    p = scene.graph[name][0][:3,3]
    np.testing.assert_array_equal(shifts[name], p.astype(np.float32)-p)
    assert 0 < np.linalg.norm(shifts[name]) < 1e-8
    with pytest.raises(ValueError):
        round_trip(scene, np.nan)
    with pytest.raises(ValueError):
        study(ROOT/"complex-workcell-001.glb")


def test_explicit_far_origin_witness():
    d = json.loads((ROOT/"workcell-proxy-precision-v1.json").read_text())
    witness = json.loads((ROOT/"workcell-proxy-translation-v1.json").read_text())
    assert [r["failing_pairs"] for r in d["cases"]] == [0, 0, 0, 0, 0, 22]
    far = d["cases"][-1]
    name = far["limiting_seat"]
    assert name == witness["placement"] and far["probe_offset_um"] == witness["probe_offset_xz_um"]
    pivot = bushings(ROOT/"complex-workcell-001.glb")[name].bounds.mean(axis=0)
    pivot[1] = .787
    mesh = bushings(ROOT/"workcell-bushing-collision-v1.glb")[name]
    x, z = far["limiting_shift_xz_um"]
    mesh.apply_translation(np.array([x, 0., z])*1e-6)
    clearance = guided_margin_um(mesh, pivot, witness["slope_xz"], 9.555)
    assert 0 < clearance < 25
    assert clearance-25 == pytest.approx(far["minimum_surplus_um"], abs=1e-6)
