from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_bore_grid as model


@pytest.mark.parametrize("edges", [(-20.,20.),(-19.35,21.85),(-16.,34.)])
def test_interval_against_origin_sweep(edges):
    result = model.envelope(edges,10.,3.)
    x = np.arange(100000)*.0001
    residual = 3-x-5*(np.ceil((edges[0]-x)/10)+np.floor((edges[1]-x)/10))
    np.testing.assert_allclose(result["bounds_um"],[min(residual),max(residual)],atol=.00011)
    assert result["mean_square_um2"]==pytest.approx(np.mean(residual**2),abs=.002)


def test_witness_limits_and_depth():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    doc = json.loads((root/"workcell-bore-grid-v1.json").read_bytes())
    parent = (root/"workcell-bore-fiducial-v1.json").read_bytes()
    assert doc["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    prior = json.loads(parent)
    for case in doc["cases"]:
        pitch = case["pitch_um"]
        assert case["supremum_um"]>=max(np.linalg.norm(r["residual_um"]) for r in prior["cases"] if r["pitch_um"]==pitch)
        norms = [np.linalg.norm(w["residual_um"]) for w in case["witnesses"]]
        assert 0<=case["supremum_um"]-max(norms)<.0015
        assert len(norms)==4
        for w in case["witnesses"]:
            actual = model.marker.estimate(np.array(prior["observed_edges_um"]),pitch,w["phase"])
            np.testing.assert_allclose(prior["shift_um"]-actual,w["residual_um"])
            assert bool(w["adverse"])==(pitch==50)
