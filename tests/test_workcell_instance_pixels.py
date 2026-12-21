import json

import numpy as np
import pytest

from scripts import workcell_instance_pixels as model


def test_all_queries_snap_to_common_centers():
    coords = np.array([[.0,2.5],[1150.,-402.5]])
    for width in (400,401,480):
        pitch = 1280/width
        offsets = model.offsets(coords,width).reshape(2,64,9,2)
        assert np.max(abs(offsets-model.PATCH)) <= .5*pitch+1e-10
        indices = (coords[:,None,None,:]+offsets+[65,800])/pitch-model.PHASES[:,None,:]-.5
        np.testing.assert_allclose(indices,np.round(indices),atol=1e-10)


def test_batched_offsets_match_separate_rays():
    scene = model.labels.load((model.labels.ROOT/"workcell-reuse-001.glb").read_bytes())
    points = list(model.labels.sites())[1:3]
    offsets = model.offsets(np.array([p[1:] for p in points])*1000,401)/1000
    depth,owners = model.labels.sample(scene,points=points,offsets=offsets)
    for i,p in enumerate(points):
        d,o = model.labels.sample(scene,points=[p],offsets=offsets[i])
        np.testing.assert_allclose(depth[i],d[0])
        np.testing.assert_array_equal(owners[i],o[0])
    with pytest.raises(ValueError):
        model.labels.sample(scene,points=points,offsets=offsets[:1])


def test_replay_and_owner_change():
    data = model.study()
    assert data == json.loads((model.labels.ROOT/"workcell-instance-pixels-v1.json").read_text())
    a,b,*rest = data["cases"]
    assert a["wrong_hits"] == b["wrong_hits"] == 576
    assert not set(a["wrong_by_site"]).intersection(b["wrong_by_site"])
    assert all(r["conditional_bound_and_all_hits"] == 120 for r in rest)
    for r in data["cases"]:
        assert sum(sum(v.values()) for v in r["wrong_by_site"].values()) == r["wrong_hits"]
