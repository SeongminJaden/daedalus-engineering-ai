import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_orientation_rotation import ROOT, study, sweep


def test_plane_gradient_is_invariant_to_rotation():
    patch = trimesh.Trimesh(vertices=[[x, .1*x-.2*z, z] for x in (-.04, .04) for z in (-.04, .04)],
                            faces=[[0, 1, 2], [2, 1, 3]], process=False)
    angles = sweep(patch, [0, 0])
    assert angles.shape == (16, 4, 18)
    np.testing.assert_allclose(angles, np.degrees(np.arctan(np.hypot(.1, .2))), atol=1e-8)
    with pytest.raises(ValueError, match="Missing depth"):
        sweep(patch, [.03, .03])
    with pytest.raises(ValueError, match="archived"):
        study(ROOT / "complex-workcell-001.glb")


def test_rotation_baseline_and_witnesses():
    r = json.loads((ROOT / "workcell-orientation-rotation-v1.json").read_bytes())
    counts = np.array(r["above_by_span_and_rotation"])
    assert list(counts[:, 0]) == [203, 201, 160, 63]
    assert (counts.min(axis=1) >= r["above_all_rotations_by_span"]).all()
    assert (counts.max(axis=1) <= r["above_any_rotation_by_span"]).all()
    assert r["above_every_span_at_zero"] == 47
    sites = r["persistent_sites"]
    assert r["above_every_span_and_rotation"] == len({(v["name"], v["site"]) for v in sites}) == len(sites) == 20
    assert all(v["min_deg"] > 5 for v in sites)
    assert [v["counts"] for v in r["depth_only_at_1_mm"] if v["reference"] == "1111"] == [[18, 18, 18, 7]]
