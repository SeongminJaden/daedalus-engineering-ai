import json

import numpy as np
import pytest

from scripts.workcell_shared_yaw import ROOT, first_loss, study


def test_shared_angle_is_not_halved_by_averaging():
    lever = np.array([[10000.,0.]])
    normals = np.array([[0.,1.]])
    lo,hi,gaps = first_loss(lever,np.array([[4.]]),normals,.0001)
    assert lo < np.arcsin(.0004)-.0001 <= hi
    assert gaps[0]==pytest.approx(4-10000*np.sin(.0001))
    with pytest.raises(ValueError):
        first_loss(lever,np.array([[0.]]),normals,.0001)


def test_reproduces_recovery_and_contact():
    saved = json.loads((ROOT/"workcell-shared-yaw-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-edge-recovery-v1.json").read_bytes())
    identity = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    assert saved["visual_sha256"] == prior["visual_sha256"]
    for a,b,old in zip(identity["results"][:2],identity["results"][2:],saved["results"][:2],strict=True):
        assert a==dict(b,scene="source")==old
    for row,original in zip(saved["results"],prior["results"],strict=True):
        for case,ref in zip(row["cases"],original["cases"],strict=True):
            assert case["initial_minimum_um"]==pytest.approx(min(ref["rows"][1]["margins_um"]),abs=1e-8)
            assert abs(min(case["margins_um"]))<1e-7
            assert case["contact_target"]==original["target"]
            assert 0<case["contact_bound_urad"]-case["clear_bound_urad"]<1e-6
        nominal,uncertain=row["cases"]
        assert uncertain["contact_bound_urad"]<nominal["contact_bound_urad"]
