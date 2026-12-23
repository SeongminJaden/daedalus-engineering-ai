import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_clone_gate as gate


def _training_inputs():
    train=json.loads((gate.data/gate.adapter.bc.TRAIN).read_bytes())
    return np.array([np.subtract(s["goal_xyz"],s["tool_xyz"]) for e in train["episodes"] for s in e["samples"]])


def test_interior_and_vertex_use_exact_clone():
    xs=_training_inputs()
    hull=gate.ConvexHull(xs)
    for point,boundary in [(xs.mean(axis=0),False),(xs[hull.vertices[0]],True)]:
        req=gate.adapter.make_request([0.,0.,0.],point.tolist())
        result=gate.gated_infer(req)
        assert result["status"]=="issued" and result["clone_response"]==gate.adapter.infer(req)
        d=result["max_signed_facet_distance_m"]
        assert abs(d)<1e-12 if boundary else d < -1e-12


def test_abstention_occurs_before_inference_and_rejects_corrupt_hash(monkeypatch):
    req=gate.adapter.make_request([0.,0.,0.],[1.,0.,0.])
    monkeypatch.setattr(gate.adapter,"infer",lambda *_:pytest.fail("Extrapolated clone call"))
    result=gate.gated_infer(req)
    assert result["status"]=="abstained_outside_hull" and result["clone_response"] is None
    with pytest.raises(ValueError,match="digest"):
        gate.gated_infer(dict(req,request_sha256="bad"))


def test_archive_and_same_state_control_parity():
    report=gate.study()
    raw=(gate.data/"embodiment-demo-clone-gate-v1.json").read_bytes()
    assert raw==(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert [r["issued_ticks"] for r in report["runs"]]==[[],[22],[]]
    controls=json.loads((gate.data/gate.PARENT).read_bytes())["runs"][::2]
    for run,tc in zip(report["runs"],controls,strict=True):
        assert run["gated"]["failed_ticks"]==run["teacher"]["failed_ticks"]==run["ungated"]["failed_ticks"]
        for row,control in zip(run["rows"],tc["rows"],strict=True):
            abstained=row["decision"]["clone_response"] is None
            assert (row["target_source"]=="teacher_after_abstention")==abstained
            if abstained and row["q_before_rad"]==control["q_before_rad"]:
                assert (row["command_m"],row["q_rad"])==(control["command_m"],control["q_rad"])
            assert row["torque_pass"] and row["within_joint_limits"]
