import json

import numpy as np
import pytest

from scripts.workcell_joint_contact import ROOT, bracket, study


def test_linear_crossing_and_unresolved_curvature():
    args = (np.array([1.]),np.array([[1.,0.]]),np.array([0.,2.]),np.array([3.,0.]))
    r = bracket(*args,np.zeros(2),np.array([2.,0.]))
    assert r["clear_scale"] < .5 == r["blocked_scale"]
    with pytest.raises(ValueError,match="earlier contact"):
        bracket(*args,np.array([2.,0.]),np.array([2.,0.]))


def test_no_combined_contact_in_identity():
    assert not study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)["cases"]


def test_archived_contact_brackets_cover_all_interactions():
    saved = json.loads((ROOT/"workcell-joint-contact-v1.json").read_bytes())
    controls = json.loads((ROOT/"workcell-tray-ablation-v1.json").read_bytes())
    assert saved["visual_sha256"] == controls["visual_sha256"]
    expected = [(r["witness_index"],t) for r in controls["cases"] for t in r["visual"]["combined_only"]]
    assert [(r["witness_index"],r["target"]) for r in saved["cases"]] == expected
    for r in saved["cases"]:
        assert 0 < r["blocked_scale"]-r["clear_scale"] < 1e-9
        assert r["clear_gap_um"]>0>=r["blocked_gap_um"]
