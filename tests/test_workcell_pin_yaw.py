from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_pin_yaw as model


def test_rigid_centers_and_corners():
    sites = np.array([[0., 0.], [1., 0.], [2., 1.]])
    centers, corners = model.transform(sites, 90.)
    np.testing.assert_allclose(centers, [[1., -1.], [1., 0.], [0., 1.]], atol=1e-14)
    np.testing.assert_allclose(corners[0], [.001, -.001])


def test_zero_and_yaw_witnesses():
    raw = (model.prior.ROOT / "workcell-pin-stagger-window-v1.json").read_bytes()
    doc = json.loads((model.prior.ROOT / "workcell-pin-yaw-v1.json").read_text())
    assert doc["parent_sha256"] == model.PARENT == sha256(raw).hexdigest()
    rows = {(r["asset"], r["degrees"]): r["sites"] for r in doc["cases"]}
    assert len(rows) == 18
    zero = min(s["bound_mm"] for (key, deg), sites in rows.items() if deg == 0 for s in sites)
    assert zero == pytest.approx(json.loads(raw)["cases"][0]["all_sites"]["nominal_margin_mm"])
    for (key, deg), sites in rows.items():
        assert all(s["bound_mm"] > 0 and not s["witness"] for s in sites[1:])
        if abs(deg) >= .4 or (key == "source" and abs(deg) == .25):
            assert sites[0]["witness"]["roller"] == ("roller-04" if deg < 0 else "roller-05")
            assert sites[0]["bound_mm"] < 0
        else:
            assert sites[0]["bound_mm"] > 0 and not sites[0]["witness"]
