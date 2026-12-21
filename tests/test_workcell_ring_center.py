import json
import os

import numpy as np
import pytest

from scripts.workcell_ring_center import ROOT, circle, study


def test_circle_center_independent_of_edge_subdivision():
    v = np.array([[1,0],[0,1],[-1,0],[0,-1],[1,0]], dtype=float) + [3,4]
    v = np.insert(v, 1, .8*v[0]+.2*v[1], axis=0)
    edges = np.stack((v[:-1],v[1:]), axis=1)
    np.testing.assert_allclose(circle(edges), [3,4], atol=1e-12)
    with pytest.raises(ValueError):
        circle(np.repeat(edges[:1], 4, axis=0))


def test_contact_archive():
    data = json.loads((ROOT/"workcell-ring-center-400.json").read_bytes())
    assert len({(r["name"], r["scene"], r["method"]) for r in data["rows"]}) == 216
    for scene, expected in (("source",[36,36,36]), ("export",[0,14,17])):
        assert [sum(r["contact_mm"] is None for r in data["rows"] if r["scene"] == scene and r["method"] == method)
                for method in ("box","inner","outer")] == expected


@pytest.mark.skipif("WORKCELL_400_GLB" not in os.environ, reason="Requires original job 400 visual GLB")
def test_original_export():
    assert study(os.environ["WORKCELL_400_GLB"]) == json.loads((ROOT/"workcell-ring-center-400.json").read_bytes())


def test_three_slices_preserve_midpoint_and_site_identity():
    archive = json.loads((ROOT/"workcell-ring-heights-400.json").read_bytes())
    rows = {(r["scene"],r["name"],r["method"]):r for r in archive["rows"]}
    assert len(rows) == len(archive["rows"]) == 648
    for r in json.loads((ROOT/"workcell-ring-center-400.json").read_bytes())["rows"]:
        key = r["scene"], r["name"]
        method = r["method"]
        if method == "box":
            assert rows[key + (method,)] == r
            continue
        assert rows[key + (method+"_mid",)] == dict(r, method=method+"_mid")
        points = [rows[key + (method+"_"+h,)]["offset_xz_m"] for h in ("low","mid","high")]
        np.testing.assert_allclose(rows[key + (method+"_median",)]["offset_xz_m"],
                                   np.median(points, axis=0), atol=1e-15, rtol=0)
    assert all(r["gap_um"]>0 for r in rows.values() if r["scene"]=="source")
    for ring, gained, lost in (("inner",{"bushing-0-2"},set()), ("outer",{"bushing-2-2"},{"bushing-3-4"})):
        mid, median = [{name for (s,name,m),r in rows.items() if s=="export" and m==ring+h
                        and r["contact_mm"] is None} for h in ("_mid","_median")]
        assert (median-mid, mid-median) == (gained, lost)


@pytest.mark.skipif("WORKCELL_400_GLB" not in os.environ, reason="Requires original job 400 visual GLB")
def test_multi_original_export():
    assert study(os.environ["WORKCELL_400_GLB"], multi=True) == json.loads(
        (ROOT/"workcell-ring-heights-400.json").read_bytes())
