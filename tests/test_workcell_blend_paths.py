import json

import numpy as np

from scripts.workcell_blend_paths import ROOT, study


def test_unfiltered_grid_and_nested_bounds():
    rows = json.loads((ROOT/"workcell-blend-paths-v1.json").read_bytes())["cases"]
    grid = {(c["scene"],c["edge_weight"],c["limit_um"],c["radius_um"]):c for c in rows}
    assert len(grid)==len(rows)==200
    for scene in ("source","visual"):
        for w in (0,.25,.5,.75,1):
            gap = np.array([[list(grid[scene,w,d,r]["margins_um"].values()) for r in (0,1,2,5)]
                            for d in (0,5,10,15,20)])
            assert gap.shape==(5,4,4,5)
            assert all(np.all(np.diff(gap,axis=i)<=1e-8) for i in (0,1))
    for c in rows:
        margins = np.array(list(c["margins_um"].values()))
        assert (margins>0).sum()==c["clear"]
        assert margins.min()==c["minimum_um"]
    assert [grid["visual",w,5,5]["clear"] for w in (0,.25,.5,.75,1)]==[12,14,20,20,20]


def test_identity_control_matches_frozen_source():
    saved = json.loads((ROOT/"workcell-blend-paths-v1.json").read_bytes())
    live = study((ROOT/"complex-workcell-001.glb").read_bytes(),candidate=True)
    for a,b,old in zip(live["cases"][:100],live["cases"][100:],saved["cases"][:100],strict=True):
        assert a == dict(b,scene="source") == old
