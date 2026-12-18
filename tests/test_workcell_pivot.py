import json

import numpy as np

from scripts.workcell_pivot import ROOT, inputs, study


def test_source_pivot_control_and_conservative_angular_budget():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    result = study(raw, candidate=True)
    assert result["source"] == result["visual"]
    data = result["source"]
    assert [r["count"] for r in data["guaranteed_clear"]] == [36]*6+[0]
    _, _, _, nominal, _, groups, axes, normals, support = inputs(raw, candidate=True)
    for e in (0, 5, 10, 15):
        angle = data["sufficient_angle_bounds_mrad"][f"pivot_{e}um"]*.001
        for j, group in enumerate(groups):
            pivot = nominal[groups == group].mean(axis=0)
            for t in (-angle*.999, angle*.999):
                c, s = np.cos(t), np.sin(t)
                command = (nominal[j]-pivot) @ np.array([[c, s], [-s, c]]) + pivot
                assert (support - (command-axes[j]) @ normals.T).min() > .00998 + e*1e-6


def test_export_limiting_normal_attains_pivot_bound():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    ref, _, keys, nominal, _, groups, axes, normals, support = inputs(raw, candidate=True)
    archive = json.loads((ROOT/"workcell-pivot-v1.json").read_bytes())
    assert archive["visual_sha256"] == ref["visual_sha256"]
    assert keys == archive["site_order"]
    for j, row in enumerate(archive["visual"]["sites"]):
        pivot = nominal[groups == groups[j]].mean(axis=0)
        theta = row["rotation_error_mrad"]*.001
        c, s = np.cos(theta), np.sin(theta)
        command = (nominal[j]-pivot) @ np.array([[c,s],[-s,c]]) + pivot
        for e in (0, 5):
            shifted = command + np.array(row["limiting_normal_xz"])*e*1e-6
            actual = ((support - (shifted-axes[j]) @ normals.T).min()-.00998)*1e6
            np.testing.assert_allclose(actual, row["signed_margin_um"]-e, atol=1e-8, rtol=0)
    assert [r["count"] for r in archive["visual"]["guaranteed_clear"]] == [24,23,20,17,8,5,0]
