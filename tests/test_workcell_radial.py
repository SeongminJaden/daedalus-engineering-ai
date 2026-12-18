import json

import numpy as np
import pytest

from scripts.workcell_radial import CHECK, CORNERS, ORIGIN, RADIUS, ROOT, distort, study


@pytest.mark.parametrize("peak", [-40., 20.])
def test_affine_checks_miss_radial_peak(peak):
    fixed = np.vstack([CORNERS, ORIGIN])
    np.testing.assert_allclose(distort(fixed, peak), fixed, atol=1e-15, rtol=0)
    assert (distort(CHECK, peak)-CHECK)[0]*1e6 == pytest.approx(peak)
    radii = np.linspace(0., RADIUS, 1001)
    line = ORIGIN+np.column_stack((radii, np.zeros_like(radii)))
    assert abs(distort(line, peak)-line).max()*1e6 <= abs(peak)+1e-9


def test_offline_source_loses_commands_with_zero_corner_error():
    r = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert r["source"] == r["visual"]
    assert [s["clear"] for s in r["source"]] == [40,40,30,0,0]


def test_unchanged_total_can_hide_reversals():
    r = json.loads((ROOT/"workcell-radial-v1.json").read_bytes())
    old = json.loads((ROOT/"workcell-frame-v1.json").read_bytes())
    assert r["visual_sha256"] == old["visual_sha256"]
    for k in ("source", "visual"):
        base = old["cases"][0][k]["methods"]["original"]["clear"]
        for row in r[k]:
            assert row["clear"] == base + len(row["gained_indices"]) - len(row["lost_indices"])
            assert not set(row["gained_indices"]) & set(row["lost_indices"])
    last = r["visual"][-1]
    assert len(last["lost_indices"]) == len(last["gained_indices"]) == 2
