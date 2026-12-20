import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_proxy_translation import ROOT, adverse_direction, guided_margin_um, study


def test_lateral_shift_with_vertical_pin():
    wall = trimesh.creation.box(extents=[.002, .03, .04]).apply_translation([.012, 0., 0.])
    direction = adverse_direction(wall, np.zeros(3), [0., 0.])
    np.testing.assert_allclose(direction, [-1., 0., 0.], atol=1e-10)
    with pytest.raises(ValueError, match="archived"):
        study(ROOT/"complex-workcell-001.glb")


def test_explicit_mesh_translation_replays_witness():
    from scripts.measure_bushing_probe_tilt import bushings
    record = json.loads((ROOT/"workcell-proxy-translation-v1.json").read_bytes())
    name = record["placement"]
    pivot = bushings(ROOT/"complex-workcell-001.glb")[name].bounds.mean(axis=0)
    pivot[1] = .787
    mesh = bushings(ROOT/"workcell-bushing-collision-v1.glb")[name]
    x, z = record["translation_unit_xz"]
    assert np.hypot(x,z) == pytest.approx(1)
    for key, field in (("safe", "safe"), ("failing", "failure")):
        translated = mesh.copy().apply_translation(np.array([x, 0., z])*record[key+"_norm_um"]*1e-6)
        value = guided_margin_um(translated, pivot, record["slope_xz"], 9.555)-25
        assert value == pytest.approx(record["surplus_at_"+field+"_um"], abs=1e-6)
        assert bool(value >= 0) == (key=="safe")
    assert record["safe_norm_um"] <= record["minimum_surplus_um"] < record["failing_norm_um"]
