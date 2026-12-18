import json

import numpy as np

from scripts.workcell_datum import ROOT, correct, study


def test_fixed_reference_preserves_real_motion_in_both_axes():
    pair = np.array([[.02, .07], [.045, .08]])
    bias = np.array([.0001, -.00003])
    drift = np.array([-.0001, .00002])
    datum = np.array([-.3, .2])
    np.testing.assert_allclose(correct(pair+drift+bias, datum+bias, datum), pair+drift, atol=1e-15, rtol=0)
    np.testing.assert_allclose(correct(pair+drift+bias, datum+drift+bias, datum), pair, atol=1e-15, rtol=0)


def test_independent_datum_survives_opposing_motion():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    for case in report["cases"]:
        assert case["source"] == case["visual"]
        assert case["source"]["fixed_datum"]["robust_at_5um"] == 20
        assert case["source"]["raw"]["both_clear"] == (0 if case["bias_x_um"] else 20)
        assert case["source"]["moving_datum"]["both_clear"] == (0 if case["drift_x_um"] else 20)


def test_export_reconciles_every_pair_against_frozen_control():
    report = json.loads((ROOT/"workcell-datum-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-diagonal-check-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    for field in ("source", "visual"):
        assert report["targets"] == [r["target"] for r in prior[field]["rows"]]
        expected = [r["gaps_um"] for r in prior[field]["rows"]]
        for case in report["cases"]:
            np.testing.assert_allclose(case[field]["fixed_datum"]["pair_gaps_um"], expected, atol=1e-8, rtol=0)
