import json
from types import SimpleNamespace
import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_slope_tracking as tracking
from projects.manipulator.embodiment_fixture_matched import compare


def test_plant_mass_override_isolated_from_controller_and_predictor(monkeypatch):
    masses=[]
    def point(arm,q,v,mass,com):
        masses.append(mass)
        return np.zeros((1,1)),np.zeros(1),np.zeros(1)
    monkeypatch.setattr(tracking,"point_terms",point)
    monkeypatch.setattr(tracking,"mass_matrix",lambda *args: np.eye(1))
    monkeypatch.setattr(tracking,"inverse_dynamics",lambda *args: np.zeros(1))
    monkeypatch.setattr(tracking,"forward_kinematics",lambda arm,q: SimpleNamespace(tool_position=lambda: q))
    arm=SimpleNamespace(dof=1,within_limits=lambda q,tol: True)
    spec=dict(reference=dict(transfer_s=1.),controller=dict(hz=2,plant_rk4_hz=4,nominal_payload_kg=.5,
              known_payload_center_tool_m=[0.]*3,gain_kp=36.,gain_kd=12.),
              qualification=dict(output_limits_nm=[10.]),evaluator_only=dict(physical_payload_kg=.55))
    for override,m in ((None,.55),(.73,.73),(.5,.5)):
        masses.clear()
        tracking.simulate(arm,lambda t,nu=0: np.zeros(1),spec,plant_payload_kg=override)
        assert masses==[.5]+[m]*8+[.5]*5+[m]*8
    with pytest.raises(ValueError):
        tracking.simulate(arm,None,spec,plant_payload_kg=float("nan"))


def test_pair_guard_and_incomplete_result():
    control=dict(mode="a",task_sha256="t",design_sha256="d",status="failed")
    with pytest.raises(ValueError):
        compare(control,dict(control,design_sha256="other"))
    assert compare(control,control)["matched_minus_mismatch"] is None


def test_paired_archive_contains_all_scores():
    report=json.loads((tracking.ROOT/"embodiment-fixture-matched-v1.json").read_bytes())
    assert {c["mode"] for c in report["cases"]}=={"finite_difference","task_jacobian"}
    for row in report["cases"]:
        assert row["matched"]["transfer_samples"]==row["mismatch"]["transfer_samples"]==97
        assert row["matched_minus_mismatch"]["transfer_position_rms_m"]==(
            row["matched"]["transfer_position_rms_m"]-row["mismatch"]["transfer_position_rms_m"])
