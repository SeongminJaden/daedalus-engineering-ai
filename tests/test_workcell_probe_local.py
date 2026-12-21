import json
from pathlib import Path

import numpy as np
import pytest
from trimesh.triangles import closest_point

from scripts.workcell_probe_local import nearest, RADIUS, PROFILE, PARENT, archive


def test_closest_box_need_not_be_closest_face():
    tri = np.array([[[0.,10,0],[10,0,0],[10,10,0]],
                    [[-1,-1,1],[1,-1,1],[0,1,1]],
                    [[-1,-1,9],[1,-1,9],[0,1,9]]])
    gap,count = nearest(tri,tri.min(1),tri.max(1),np.zeros(3))
    assert count == 2 and gap == 1-RADIUS
    with pytest.raises(ValueError,match="envelope"):
        nearest(tri,tri.min(1),tri.max(1),np.full(3,50.))


def test_random_queries_against_every_triangle():
    rng = np.random.default_rng(42)
    tri = rng.uniform(-10,10,(120,1,3))+rng.normal(size=(120,3,3))
    for center in rng.uniform(-5,5,(30,3)):
        gap,count = nearest(tri,tri.min(1),tri.max(1),center)
        points = closest_point(tri,np.tile(center,(len(tri),1)))
        assert gap == pytest.approx(np.linalg.norm(points-center,axis=1).min()-RADIUS)
        assert 1 <= count < len(tri)


def test_archived_queries_and_cost():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-local.json").read_text())
    assert data["parent_sha256"] == PARENT and data["profile_sha256"] == PROFILE
    controls = archive("workcell-web-400-probe-offset.json",PARENT)
    profile = archive("workcell-web-400-probe-standoff.json",PROFILE)
    for key,c in data["cases"].items():
        for path,r in c["results"].items():
            gaps = ([s["gap_um"] for s in controls["cases"][key]] if path=="offset" else
                    [s[path]["gap_mm"] for s in profile["cases"][key]])
            assert r["hit_indices"] == [i for i,g in enumerate(gaps) if g<=0]
            counts = r["candidate_counts"]
            assert len(counts)==len(gaps) and r["max_error_mm"]<=1e-9
            assert min(counts)>=1 and max(counts)<=16
            assert r["triangle_evaluations"] == sum(counts)+len(gaps)
