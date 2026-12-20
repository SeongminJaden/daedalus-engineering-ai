import json

import numpy as np
import pytest

from scripts.workcell_ring_transfer import ROOT, study, summarize, transitions


def row(offset, pair):
    return dict(offset_xz_um=[offset, 0], margins_um={"local": pair})


def test_join_by_coordinates_and_count_contact():
    before = [row(0, [1., 0.]), row(100, [-1., 1.])]
    after = [row(100, [1., 1.]), row(0, [0., 0.])]
    assert transitions(before, after)["local"] == dict(clear_to_blocked=[1, 0], blocked_to_clear=[1, 0],
                                                       both_clear=[0, 1], both_blocked=[0, 1])
    for bad in (after[:1], after*2, [row(0, [np.nan, 1.]), after[0]], after+[row(200, [0., 0.])]):
        with pytest.raises(ValueError):
            transitions(before, bad)
    with pytest.raises(ValueError, match="job 400"):
        study(ROOT / "isolated-bushing-415-source.glb")


def test_registered_layout_transfer():
    d = json.loads((ROOT / "workcell-ring-transfer-v1.json").read_bytes())
    prior = json.loads((ROOT / "workcell-ring-registration-v1.json").read_bytes())
    assert d["summary"] == summarize(d["rows"])
    assert d["transitions_415_to_400"] == transitions(prior["rows"], d["rows"])
    for density, expected in [(4, [97, 90]), (8, [31, 0]), (16, [0, 0])]:
        blocked = [r["blocked"] for k, r in d["summary"].items() if k.startswith(f"ring{density}_")]
        assert np.sum(blocked, axis=0).tolist() == expected
