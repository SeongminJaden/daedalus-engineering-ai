from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_pin_stagger_window as model


def test_joint_fit_can_fail_despite_independent_clearance():
    bounds = [(-5.1, 4.5), (-4.5, 5.1)]
    assert all(model.shared([b], 2.)["margin_mm"] > 0 for b in bounds)
    assert model.shared(bounds, 2.)["open_interval_mm"] is None
    with pytest.raises(ValueError):
        model.shared([(-5., 5.)], 5.)


def test_rigid_placement_against_each_mesh_edge():
    raw = (model.ROOT / "workcell-pin-stagger-v1.json").read_bytes()
    doc = json.loads((model.ROOT / "workcell-pin-stagger-window-v1.json").read_text())
    assert doc["parent_sha256"] == model.PARENT == sha256(raw).hexdigest()
    assert doc["sites_xz_m"] == json.loads(raw)["sites_xz_m"]
    for row in doc["cases"]:
        edges = np.array(row["edges_mm"])
        for j, result in enumerate([*row["omit_one"], row["all_sites"]]):
            retained = np.delete(edges, j, axis=0) if j < 3 else edges
            reach = 3.5 + result["width_mm"] / 2
            x = result["center_shift_mm"]
            left = x - retained[:, :, 0].max() - reach
            right = retained[:, :, 1].min() - x - reach
            assert left == pytest.approx(right)
            assert left == pytest.approx(result["margin_mm"])
            assert (left > 0) == (result["open_interval_mm"] is not None)
    small, mid, large = [r["all_sites"] for r in doc["cases"]]
    assert small["nominal_margin_mm"] > .46
    assert mid["nominal_margin_mm"] < 0 < mid["margin_mm"] < .01
    assert large["margin_mm"] < 0
    assert all(r["margin_mm"] < 0 for r in doc["cases"][-1]["omit_one"])
