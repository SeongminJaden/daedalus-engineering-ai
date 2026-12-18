import json

import numpy as np
import pytest

from scripts.workcell_marker_pair import ROOT, bound, estimate, study


def test_prediction_tracks_rigid_motion_without_rescaling():
    markers = np.array([[-.1, 0.], [.1, 0.]])
    turn = np.array([[0., 1.], [-1., 0.]])
    measured = markers @ turn * 1.01 + [.2, -.3]
    np.testing.assert_allclose(estimate(markers, measured, np.array([.03, .05])), [.15, -.27])
    with pytest.raises(ValueError):
        estimate(markers, np.zeros_like(markers), np.zeros(2))
    with pytest.raises(ValueError):
        bound(.2, .1, .1)


def test_bound_covers_independent_endpoint_perturbations():
    markers = np.array([[-.1, 0.], [.1, 0.]])
    target = np.array([0., .1])
    angles = np.arange(24)*np.pi/12
    directions = np.column_stack((np.cos(angles), np.sin(angles)))
    for error in (12e-6, .08):
        for u in directions:
            for v in directions:
                command = estimate(markers, markers + error*np.stack((u,v)), target)
                assert np.linalg.norm(command-target) <= bound(.2, .1, error)+1e-15


def test_identity_and_archived_alternative_diagonals():
    source = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    archived = json.loads((ROOT/"workcell-marker-pair-v1.json").read_bytes())
    assert archived["matches_web_400"] and not source["matches_web_400"]
    assert len(source["cases"]) == 56
    assert len({r["target"] for r in source["cases"]}) == 36
    for a,b in zip(source["cases"], archived["cases"], strict=True):
        assert a["target"] not in a["markers"]
        assert a["source"] == a["visual"] == b["source"]
        assert a["sufficient_error_um"] > 11.99
        for key in ("visual", "source"):
            assert b[key]["gap_um"] >= b["available_um"]-b[key]["bound_um"]-1e-8
    assert sum(r["visual"]["gap_um"] > 0 for r in archived["cases"]) == 3
