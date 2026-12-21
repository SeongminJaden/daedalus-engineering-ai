from hashlib import sha256
import json

import numpy as np

from scripts import workcell_pin_yaw_area as model


def test_midpoint_spacing_and_center():
    centers, corners = model.yaw.transform(np.array([[.225, -.26], [.575, -.14], [1.025, -.2]]), .25)
    grid = model.grid(centers[0], corners, 8)
    np.testing.assert_allclose(grid.mean(axis=(0, 1)), centers[0])
    np.testing.assert_allclose(grid[0, 0], centers[0] + corners[0] * 7 / 8)
    for axis in (0, 1):
        np.testing.assert_allclose(np.linalg.norm(np.diff(grid, axis=axis), axis=-1), .002 / 8)


def test_witness_shifts_and_bias_gate():
    raw = (model.ROOT / "workcell-pin-yaw-v1.json").read_bytes()
    doc = json.loads((model.ROOT / "workcell-pin-yaw-area-v1.json").read_text())
    assert doc["parent_sha256"] == model.PARENT == sha256(raw).hexdigest()
    shifts = {r["degrees"]: r["sites"][0]["witness"]["shift_mm"]
              for r in json.loads(raw)["cases"] if r["asset"] == "source" and r["sites"][0]["witness"]}
    assert len(doc["cases"]) == len(shifts) == 6
    for row in doc["cases"]:
        assert row["shift_mm"] == shifts[row["degrees"]]
        for asset in ("source", "export"):
            samples = row[asset]
            assert [s["n"] for s in samples] == [64, 128, 256, 512]
            assert abs(samples[-1]["mean_mm"] - samples[-2]["mean_mm"]) < .01
            for s in samples:
                assert abs(s["median_mm"]) < 1e-9
                assert (s["mean_mm"] > 1) == (abs(row["degrees"]) >= .4)
                assert (s["roller_hits"] == 0) == (asset == "export" and abs(row["degrees"]) == .25)
