import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_clone_gate_margin as m


def test_reproduction_and_zero_perturbation_parity():
    d=m.study()
    assert (m.gate.data/"embodiment-demo-clone-gate-margin-v1.json").read_bytes()==(
        json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert len(d["cases"])==84 and [s["issued"] for s in d["summary"]]==[7,7,1,0,0]
    for c in d["cases"]:
        z=c["probes"][2]
        assert z["request_sha256"]==c["source_request"]["request_sha256"]
        assert z["status"]==c["baseline_status"]


def test_observation_error_direction_against_planes():
    req=m.gate.adapter.make_request([.01,.02,.03],[.02,.03,.04])
    result=m.probe(req,.00025)
    planes=m.gate._planes()
    expected=max(np.dot(p[:3],[.00975,.01,.01])+p[3] for p in planes)
    assert result["facet_distance_m"]==pytest.approx(expected,abs=1e-15)
    with pytest.raises(ValueError,match="digest"):
        m.probe(dict(req,request_sha256="wrong"),.00025)


def test_boundary_and_abstention_call_count(monkeypatch):
    calls=[]
    original=m.gate.adapter.infer
    def counted(req):
        calls.append(req["request_sha256"])
        return original(req)
    monkeypatch.setattr(m.gate.adapter,"infer",counted)
    outside,boundary,inside=m.controls()["probes"]
    assert outside["response_sha256"] is None and outside["facet_distance_m"]>m.gate.EPS_M
    assert abs(boundary["facet_distance_m"])<m.gate.EPS_M
    assert inside["facet_distance_m"] < -m.gate.EPS_M
    assert calls==[boundary["request_sha256"],inside["request_sha256"]]
