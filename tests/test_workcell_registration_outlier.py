import json

import numpy as np
import pytest

from scripts.workcell_axis_registration import ROOT
from scripts.workcell_registration_outlier import fit, study


def test_target_never_enters_fit():
    grid = np.indices((3, 3)).reshape(2, -1).T * .1
    transformed = grid @ np.array([[0., 1.], [-1., 0.]]) + [.25, -.13]
    observations = transformed.copy()
    observations[4] = np.nan
    observations[0, 0] += .0001
    assert fit(grid, observations, 4)[2] is None
    observations[0, 0] += .0007
    before, after, dropped = fit(grid, observations, 4)
    assert dropped == 0 and np.linalg.norm(before-transformed[4]) > .00005
    np.testing.assert_allclose(after, transformed[4], atol=1e-12)


def test_source_control_and_archived_baseline():
    control = study((ROOT/'complex-workcell-001.glb').read_bytes(), candidate=True)
    assert not control['matches_web_400']
    archive = json.loads((ROOT/'workcell-registration-outlier-v1.json').read_bytes())
    prior = json.loads((ROOT/'workcell-flange-centers-v1.json').read_bytes())
    assert archive['visual_sha256'] == prior['visual_sha256']
    assert archive['cases'][0]['original']['min_gap_um'] == pytest.approx(
        min(prior['methods']['circle']['other_35']['gap_um'].values()))
    for report in (archive, control):
        clean, small, middle, large = report['cases']
        assert clean['discarded'] == small['discarded'] == 0
        assert large['exposed'] == large['discarded'] == large['discarded_corrupt'] == 5040
        assert large['filtered']['clear'] == large['commands'] == 5184
        assert large['original']['all_clear_trials'] == 0
    assert archive['cases'][2]['filtered']['all_clear_trials'] == 107


def test_predictive_residuals_match_explicit_refits():
    from scripts.workcell_axis_registration import rigid
    from scripts.workcell_registration_outlier import predictive_residuals
    rng = np.random.default_rng(8)
    x = rng.normal(size=(35, 2))
    y = x @ np.array([[.8, -.6], [.6, .8]]) + [.7, -.4] + rng.normal(scale=1e-4, size=x.shape)
    expected = []
    for i in range(len(x)):
        keep = np.arange(len(x)) != i
        rotation, shift = rigid(x[keep], y[keep])
        expected.append(np.linalg.norm(x[i] @ rotation + shift - y[i]))
    np.testing.assert_allclose(predictive_residuals(x, y), expected, atol=1e-14, rtol=0)


def test_predictive_failure_roster():
    report = json.loads((ROOT/'workcell-predictive-v1.json').read_bytes())
    prior = json.loads((ROOT/'workcell-registration-outlier-v1.json').read_bytes())
    assert report['visual_sha256'] == prior['visual_sha256']
    assert len(set(report['site_order'])) == 36
    for case, old in zip(report['cases'], prior['cases'], strict=True):
        assert case['original'] == old['original']
        failures = case['failed_trials']
        assert len(failures) == case['trials'] - case['filtered']['all_clear_trials']
        assert sum(len(f['blocked_indices']) for f in failures) == case['commands'] - case['filtered']['clear']
        assert all(f['site_index'] not in f['blocked_indices'] for f in failures)
