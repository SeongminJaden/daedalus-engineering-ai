import json
from types import SimpleNamespace

import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_slope_tracking as study


def test_commands_reject_hidden_only_or_duplicate_nominal():
    hidden=dict(task_id=study.TASK,role=study.ROLE,payload_kg=.55,status="evaluated")
    known=dict(hidden,payload_kg=.5)
    assert study.nominal_cell([hidden,known],.5) is known
    for invalid in ([hidden],[known,known]):
        with pytest.raises(ValueError):
            study.nominal_cell(invalid,.5)


def test_delay_predicts_from_preceding_state_and_clipped_hold(monkeypatch):
    arm=SimpleNamespace(dof=1,within_limits=lambda q,tol: True)
    monkeypatch.setattr(study,"mass_matrix",lambda *args: np.eye(1))
    monkeypatch.setattr(study,"inverse_dynamics",lambda *args: np.zeros(1))
    monkeypatch.setattr(study,"point_terms",lambda *args: (np.zeros((1,1)),np.zeros(1),np.zeros(1)))
    monkeypatch.setattr(study,"forward_kinematics",lambda arm,q: SimpleNamespace(tool_position=lambda: q))
    observed=[]
    def predict(q,v,torque,dt,model):
        observed.append((q.copy(),v.copy(),torque.copy()))
        return q,v
    monkeypatch.setattr(study,"predict",predict)
    spec=dict(controller=dict(hz=2,plant_rk4_hz=4,gain_kp=0,gain_kd=0,known_payload_center_tool_m=[0]*3,
                              nominal_payload_kg=.5),qualification=dict(output_limits_nm=[1.]),
              evaluator_only=dict(physical_payload_kg=.55),reference=dict(transfer_s=1.5))
    report=study.simulate(arm,lambda t,nu=0: np.array([2. if nu==2 else 0.]),spec)
    assert report["clip_counts"]==[3]
    np.testing.assert_allclose(observed,[[[0.],[0.],[1.]],[[.125],[.5],[1.]]])


def test_archive_preserves_pair_and_independent_score():
    report=json.loads((study.ROOT/"embodiment-fixture-slope-tracking-v1.json").read_bytes())
    assert report["split"]=="development" and report["task_id"]=="panel_rows-01"
    assert {c["mode"] for c in report["cases"]}=={"task_jacobian","finite_difference"}
    for c in report["cases"]:
        assert c["status"]=="completed" and c["updates"]==192 and c["transfer_samples"]==97
        assert c["at_2s"]["tick"]==96 and c["clip_counts"]==[0]*6
        assert c["transfer_position_rms_m"]>0 and c["rigid_command_tracking_rms_m"]>0
