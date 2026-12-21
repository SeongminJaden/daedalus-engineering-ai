from hashlib import sha256
import json

import numpy as np

from scripts import workcell_pin_reference_fault as model


def test_corner_and_center_decisions():
    root = model.tilt.prior.ROOT
    archive = json.loads((root/"workcell-pin-reference-fault-v1.json").read_bytes())
    assert archive["parent_sha256"]==model.PARENT==sha256((root/"workcell-pin-tilt-v1.json").read_bytes()).hexdigest()
    refs = model.tilt.inputs()[0]
    assert len(archive["cases"])==21
    for row in archive["cases"]:
        measured = refs.copy()
        indices = row["indices"]
        measured[:,indices] += row["bias_mm"]
        _,corner,center,ok,second = model.checks(measured,np.array(archive["center_mm"]))
        np.testing.assert_allclose(corner,row["corner_mm"])
        np.testing.assert_allclose(center,row["center_mm"])
        adjacent = len(indices)==2 and sum(indices)!=3
        assert ok==row["corner_accept"]==(not indices or adjacent)
        assert (ok and second)==row["both_accept"]==(not indices)
        if adjacent:
            assert row["failed_layouts"]>0


def test_common_reference_bias_can_evade_both_checks():
    _,_,_,corner,center = model.checks(np.full((3,4),750.),np.full(3,750.))
    assert corner and center
