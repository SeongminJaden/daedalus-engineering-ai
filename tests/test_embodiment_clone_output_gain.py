import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_clone_output_gain as sim


def test_fit_is_training_only_and_matches_independent_least_squares(monkeypatch):
    def forbidden(*args):
        pytest.fail("Fit accessed development outcomes")
    monkeypatch.setattr(sim.stations,"study",forbidden)
    monkeypatch.setattr(sim.panel,"study",forbidden)
    fitted=sim.fit()
    train=json.loads((sim.gate.data/sim.gate.adapter.bc.TRAIN).read_bytes())
    samples=[s for e in train["episodes"] for s in e["samples"]]
    weights=np.array(fitted["checkpoint"]["weights"])
    x=np.array([np.subtract(s["goal_xyz"],s["tool_xyz"])@weights for s in samples]).reshape(-1,1)
    y=np.array([s["action_m"] for s in samples]).ravel()
    independent=np.linalg.lstsq(x,y,rcond=None)[0][0]
    assert fitted["gain"]==pytest.approx(independent,abs=1e-14,rel=0)
    assert len(fitted["training_records"])==12 and fitted["adapted_action_rmse_m"]<fitted["frozen_action_rmse_m"]


def test_development_parity_and_command_vs_endpoint_error():
    r=sim.study()
    raw=(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="34ee654a8a37cce0aa83796c89d39f9879fc96c27154a167a8ceb5de8faa1880"
    trained={t["request_sha256"] for t in r["adapter"]["training_records"]}
    issued=0
    for row in r["rows"]:
        request=row["request"]
        assert request["request_sha256"] not in trained
        if row["gate"]["clone_response"] is None:
            assert row["frozen"] is None and row["adapted"] is None and row["adapted_command_m"] is None
            continue
        issued+=1
        response=row["gate"]["clone_response"]
        np.testing.assert_allclose(row["adapted_command_m"],np.add(request["tool_xyz"],np.multiply(
                                   r["adapter"]["gain"],response["tool_delta_xyz_m"])))
        arm=sim.panel.prior._changed_forearm_length(sim.panel.prior.build_arm(),dict(sim.stations.DESIGNS)[row["design"]])
        actual=forward_kinematics(arm,row["adapted"]["q_rad"]).tool_position()
        assert math.dist(actual,request["goal_xyz"])==pytest.approx(row["adapted"]["goal_error_m"])
        assert row["adapted"]["goal_error_m"] < row["frozen"]["goal_error_m"]
    assert issued==9 and len(r["rows"])==39


def test_changed_control_rejected():
    with pytest.raises(ValueError,match="Development control"):
        sim.checked(lambda:{"changed":True},sim.PANEL_SHA)
