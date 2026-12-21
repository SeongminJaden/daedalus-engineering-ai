import json

import numpy as np

from scripts.workcell_mark_gate import CENTRE, NOMINAL, select, study
from scripts.workcell_ring_center import ROOT


def test_common_shift_preserves_relative_positions():
    points = np.array([CENTRE+NOMINAL,CENTRE+NOMINAL+20,CENTRE+NOMINAL+[0,0,140,0]])
    direct, recovered, centre, turn = select(points)
    np.testing.assert_array_equal(direct,[True,True,False])
    np.testing.assert_array_equal(recovered,[False,False,True])
    np.testing.assert_allclose(centre,[CENTRE,CENTRE+20,CENTRE])
    np.testing.assert_allclose(turn,1.)


def test_replay_and_abstentions():
    doc = study()
    assert doc == json.loads((ROOT/"workcell-mark-gate-400.json").read_bytes())
    assert len(doc["cases"]) == 12
    for r in doc["cases"]:
        assert r["direct"]+r["recovered"]+r["withheld"] == 256
        assert r["recovered_contacts"] == 0
        if r["case"]=="common":
            assert r["direct"]==256
            assert r["direct_contacts"] == {2048:8773,4096:9216}[r["width_px"]]
        elif r["case"]=="both":
            assert r["withheld"]==256 and r["minimum_um"] is None
        else:
            assert r["minimum_um"]>9
            assert r["recovered"] == (256 if r["case"] in ("right","lower") else 0)
