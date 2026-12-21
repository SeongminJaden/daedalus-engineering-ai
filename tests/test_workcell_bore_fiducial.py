from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_bore_fiducial as model


def test_centroid_against_explicit_grid():
    edges = np.array([[-21.,-27.],[35.,43.]])
    for phase in ([0.,0.],[.4,.1],[.9,.3]):
        xy = np.stack(np.meshgrid(np.arange(-6,7),np.arange(-6,7)),axis=-1)
        grid = (xy+phase)*10
        inside = grid[((grid>=edges[0]) & (grid<=edges[1])).all(axis=-1)]
        np.testing.assert_allclose(model.estimate(edges,10,phase),inside.mean(axis=0),atol=1e-12)
    with pytest.raises(ValueError):
        model.estimate(edges,100,[.5,.5])


def test_reference_and_shifted_grid():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    data = json.loads((root/"workcell-bore-fiducial-v1.json").read_bytes())
    parent = (root/"workcell-bore-stability-v1.json").read_bytes()
    assert data["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    assert set(data["sites"])==model.prior.NAMES
    edges = np.array(data["observed_edges_um"])
    for pitch in (0,10,25,50):
        rows = [r for r in data["cases"] if r["pitch_um"]==pitch]
        assert len(rows)==(9 if pitch else 1)
        assert sum(bool(r["adverse"]) for r in rows)==(3 if pitch==50 else 0)
        for row in rows:
            mid = model.estimate(edges,pitch,row["phase"]) if pitch else edges.mean(axis=0)
            np.testing.assert_array_equal(data["shift_um"]-mid,row["residual_um"])
            for name,pair in row["adverse"].items():
                assert name in model.prior.NAMES
                assert any(x.get("error_lower_mm",0)>.05 for x in pair.values())
