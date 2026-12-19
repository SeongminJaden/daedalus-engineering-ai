import json

import numpy as np
import pytest

from scripts.workcell_contact_order import ordered, study
from scripts.workcell_joint_contact import ROOT


def test_known_second_leg_thresholds():
    # At full marker motion the 10 um lever advances 10/sqrt(101) um.
    r = ordered(np.array([1.5]),np.array([[0.,1.]]),np.array([10.,0.]),
                np.array([100.,0.]),np.array([0.,10.]),np.array([0.,1.]))
    assert r["markers_first"]["blocked_scale"] == pytest.approx(1.5-10/np.sqrt(101))
    assert r["translation_first"]["blocked_scale"] == pytest.approx(5/np.sqrt(99.75))


def test_source_and_prior_joint_cases():
    assert not study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)["cases"]
    saved = json.loads((ROOT/"workcell-contact-order-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-joint-contact-v1.json").read_bytes())
    assert saved["visual_sha256"] == prior["visual_sha256"]
    for case,old in zip(saved["cases"],prior["cases"],strict=True):
        assert case["witness_index"] == old["witness_index"]
        assert all(old[k]==v for k,v in case["joint"].items())
        for mode in ("translation_first","markers_first"):
            assert case[mode]["facet"] == old["facet"]
            assert case[mode]["clear_gap_um"] > 0 >= case[mode]["blocked_gap_um"]
