import json

import numpy as np
from projects.manipulator import embodiment_arch_probe_gauge_torque as model


def test_reproduction_and_load_path_controls():
    doc = model.study()
    root = model.frontier.prior.support.grid.fixed.bc.ROOT
    archive = root/"embodiment-arch-probe-gauge-torque-v1.json"
    assert archive.read_bytes() == (json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    assert len(doc["cases"]) == 12
    for r in doc["cases"]:
        assert [c["wall_mm"] for c in r["candidates"]] == [2.5,3,4]
        for method in ("direct_ik","clone"):
            first = r["candidates"][0]["states"][method]
            for c in r["candidates"]:
                s = c["states"][method]
                assert c["density_kg_m3"] == 2670
                assert s["external_nm"] == first["external_nm"]
                assert np.allclose(np.subtract(s["zero_wrench_hold_nm"],s["external_nm"]),
                                   s["required_hold_nm"],atol=1e-14,rtol=0)
                assert s["independent_axis_projection_error_nm"] <= 1e-14
                if c["wall_mm"] > 2.5:
                    assert s["delta_vs_thinnest_mass_balance_error_nm"] < 1e-12
                    delta = np.subtract(s["required_hold_nm"],first["required_hold_nm"])
                    assert np.max(abs(delta[[0,3,4,5]])) < 1e-12
                    assert min(abs(delta[[1,2]])) > 1e-3
