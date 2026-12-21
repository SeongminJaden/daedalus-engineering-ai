import json

import numpy as np
import pytest

from scripts.workcell_bore_reference import classify, study
from scripts.workcell_ring_center import ROOT


def test_threshold_is_inclusive():
    yes,no = classify([5,10,15,15.001],5)
    np.testing.assert_array_equal(yes,[True,False,False,False])
    np.testing.assert_array_equal(no,[False,False,False,True])
    for distance,radius in ((-1,1),(1,-1),(np.nan,0),(0,np.inf)):
        with pytest.raises(ValueError):
            classify(distance,radius)


def test_paired_slip_and_rigid_motion():
    d = study()
    assert d == json.loads((ROOT/"workcell-bore-reference-400.json").read_bytes())
    for row in d["cases"]:
        for bound in row["bounds"]:
            assert bound["always_accept"]+bound["always_reject"]+bound["uncertain"]==256
        five,eight = row["bounds"][1:3]
        if row["case"]=="mark_slip":
            assert five["always_reject"]==256 and row["contacts"]>0
            assert eight["possibly_accepted_contacts"] == (681 if row["width_px"]==2048 else 0)
        else:
            assert row["min_gap_um"]>8 and row["contacts"]==0
            assert five["always_accept"] == (255 if row["width_px"]==2048 else 256)
