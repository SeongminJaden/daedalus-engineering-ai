import json

import numpy as np
import pytest

from scripts import workcell_pin_refinement as model


def test_dense_decision_only_on_selected_sites():
    sparse = np.array([-23.,1.,5.,23.])
    dense = -sparse
    crown = np.array([True,True,True,False])
    answer,mask = model.choose(sparse,dense,1.,crown)
    assert mask.tolist()==[True,True,False,True]
    assert answer.tolist()==[True,False,True,False]
    with pytest.raises(ValueError):
        model.choose(sparse,dense,-1.)


def test_nested_rays():
    for r in range(4):
        for c in range(4):
            sparse = {(i,j) for i in range(r,16,4) for j in range(c,32,4)}
            dense = {(i,j) for i in range(r%2,16,2) for j in range(c%2,32,2)}
            assert sparse<dense and len(dense-sparse)==96


def test_archived_refinement_limits():
    data = json.loads((model.prior.ROOT/"workcell-pin-refinement-v1.json").read_bytes())
    assert model.study()==data
    guarded = [r for r in data["cases"] if r["crown_check"]]
    assert sum(r["layouts"] for r in guarded[:-1])==3600
    assert all(r["joint_failures"]==r["dense_failures"]==0 for r in guarded[:-1])
    assert sum(r["refinements"][2] for r in guarded[:-1])==16640
    assert guarded[-1]["joint_failures"]==guarded[-1]["dense_failures"]==272
    for r in data["cases"]:
        if r["radius_px"]==5 and not r["crown_check"]:
            assert r["joint_failures"]==32 and r["missed_trigger"]["sparse_margin_mm"]<-22
