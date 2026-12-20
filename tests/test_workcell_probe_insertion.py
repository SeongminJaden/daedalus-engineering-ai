import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_probe_insertion import ROOT, study, tally, world_slopes


def test_world_frame_recovery_at_every_orientation():
    patch = trimesh.Trimesh(vertices=[[x, .13*x-.27*z, z] for x in (-.04, .04) for z in (-.04, .04)],
                            faces=[[0, 1, 2], [2, 1, 3]], process=False)
    slopes = world_slopes(patch, [.0002, -.0002], 15)
    np.testing.assert_allclose(slopes, np.broadcast_to([.13, -.27], (4, 18, 2)), atol=1e-10)


def test_contact_blocks_even_below_threshold():
    flags = np.array([True, True, False, False])
    assert tally(flags, np.array([1., -1., 0., 1.])) == dict(
        above_blocked=1, above_clear=1, within_blocked=1, within_clear=1)
    with pytest.raises(ValueError):
        tally(flags, np.full(4, np.nan))
    with pytest.raises(ValueError, match="geometry"):
        study(ROOT/"complex-workcell-001.glb", ROOT/"isolated-bushing-415-source.glb")


def test_transfer_counts_and_guided_replay():
    data = json.loads((ROOT/"workcell-probe-insertion-v1.json").read_text())
    prior = json.loads((ROOT/"workcell-probe-transfer-v1.json").read_text())
    for key, row in data["results"].items():
        assert row["above_by_offset"] == prior["results"][key]["above_by_offset"]
        for target in ("source", "export"):
            c = row[target]["counts"]
            assert sum(c.values()) == 1800
            assert c["above_blocked"] + c["above_clear"] == sum(row["above_by_offset"])
            assert row[target]["vertical_um"] > 0
    isolated = data["results"]["isolated415"]
    assert isolated["export"]["counts"]["within_blocked"] == 68
    assert isolated["source"]["counts"]["within_blocked"] == 36
