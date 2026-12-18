import pytest

from projects.manipulator import embodiment_origin_hold as pilot


@pytest.mark.parametrize("role",pilot.ROLES)
def test_replayed_estimator_uses_selected_phase_and_own_history(monkeypatch,role):
    archived = pilot.origin_source(role)
    reference = next(r for r in archived["fits"] if r["position_phase"]==0. and r["velocity_phase"]==.5)
    original = pilot.source()[role]
    def run(arm,design,sub,limit,**kwargs):
        assert kwargs["hold_mass_estimator"](archived["input_history"])==pytest.approx(reference["mass_kg"],abs=1e-11)
        assert kwargs["actual_payload_kg"]==.55
        return dict(status="sampled_joint_travel_violation",elapsed_s=2.5,stop_joints=["j2"],
                    first_clip_s=[None]*6,clip_steps=[1]*6,peak_requested_nm=[11.]*6)
    monkeypatch.setattr(pilot,"replay",run)
    monkeypatch.setattr(pilot,"phases",lambda *args:(original["transfer"],dict(at_3s=None)))
    record = pilot.case(role)
    assert record["transfer_matches_zero_origin"] and record["comparison"] is None
    assert record["stop_joints"]==["j2"] and record["minimum_torque_margin_nm"]==-1.


def test_comparison_signed_and_requires_verified_transfer():
    previous = dict(at_3s=dict(position_norm_m=.01,angle_rad=.02))
    actual = dict(at_3s=dict(position_norm_m=.012,angle_rad=.01))
    delta = pilot.comparison(True,actual,previous)
    assert delta["position_change_m"]==pytest.approx(.002)
    assert delta["angle_change_rad"]==pytest.approx(-.01)
    assert pilot.comparison(False,actual,previous) is None
