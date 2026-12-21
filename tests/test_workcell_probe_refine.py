import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_probe_refine as model


@pytest.mark.parametrize("height,status",[(13.56,"clear"),(13.54,"possible_contact"),(13.55,"unresolved")])
def test_face_interior_with_registration(height,status):
    tri = np.array([[[-3,height,-5],[3,height,-5],[0,height,5]]])
    path = np.array([[-1.,0.,0.],[1.,0.,0.]])
    error = np.array([.5,.05,1.])
    result = model.refine(path,tri,error)
    w = result["witness"]
    assert result["status"] == status
    assert result["lower_mm"] <= height-13.55 <= w["upper_mm"]
    weights = np.array(w["weights"])
    assert min(weights)>=0 and weights.sum() == pytest.approx(1)
    assert 0<=w["fraction"]<=1 and np.all(np.abs(w["shift_mm"])<=error)
    center = path[0]+w["fraction"]*(path[1]-path[0])+w["shift_mm"]
    assert np.linalg.norm(weights@tri[0]-center)-13.5 == pytest.approx(w["upper_mm"],abs=2e-9)


def test_far_faces_capped():
    path = np.array([[0.,0.,0.],[1.,0.,0.]])
    result = model.refine(path,np.full((1,3,3),100.),np.ones(3))
    assert result["lower_mm"] == .05 and result["witness"] is None


def test_refined_only_inconclusive_paths():
    archive = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-refine.json"
    data = json.loads(archive.read_text())
    parent = model.scan.archive("workcell-web-400-probe-slew.json",model.PARENT)
    assert data["parent_sha256"] == model.PARENT
    keys = lambda rows: [(r["ramp_mm"],r["omitted_tick"],r["rate_mm_s"]) for r in rows]
    assert keys(data["cases"]) == keys(c for c in parent["cases"] if c["geometry"]["export"]["status"]=="unresolved")
    for c in data["cases"]:
        assert 0 < c["lower_mm"] <= c["witness"]["upper_mm"] < c["lower_mm"]+1e-7
