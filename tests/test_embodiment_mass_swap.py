import copy
import pytest

from projects.manipulator import embodiment_mass_swap as swap


@pytest.mark.parametrize("role",swap.ROLES)
def test_cross_assigns_only_hold_mass(monkeypatch,role):
    prior = swap.source()
    own = prior[role]
    other = next(r for r in swap.ROLES if r!=role)
    def replay(arm,design,subdivisions,limit,**kw):
        assert design["design_sha256"]==own["design_sha256"]
        assert kw["actual_payload_kg"]==.55
        assert kw["hold_model_payload_kg"]==prior[other]["estimation"]["mass_kg"]
        return dict(status="sampled_joint_travel_violation",elapsed_s=2.5,stop_joints=["shoulder"],
                    clip_steps=[2]*6,peak_requested_nm=[11.]*6)
    monkeypatch.setattr(swap,"replay",replay)
    monkeypatch.setattr(swap,"phases",lambda *args:(own["transfer"],dict(at_3s=None)))
    row = swap.off_diagonal(role)
    assert row["status"]=="sampled_joint_travel_violation" and row["stop_joints"]==["shoulder"]
    assert row["source"]=="replayed" and row["mass_source"]==other
    assert row["transfer_matches_archive"] and row["minimum_torque_margin_nm"]==-1.


def test_equivalence_catches_signed_pose_drift_with_unchanged_norm():
    transfer = swap.source()["candidate"]["transfer"]
    changed = copy.deepcopy(transfer)
    changed["terminal"]["position_base_m"][1] *= -1
    assert not swap.equivalent(changed,transfer)


def test_effects_condition_on_other_factor_and_retain_missing():
    cells = [dict(arm=arm,mass_source=mass,transfer_matches_archive=True,hold=dict(at_3s=dict(position_norm_m=value)))
             for (arm,mass),value in zip(((a,m) for a in swap.ROLES for m in swap.ROLES),(.5,.3,.4,.25))]
    diff = swap.effects(cells)
    assert diff["baseline_minus_candidate_arm_m"]==pytest.approx(dict(candidate=-.1,baseline=-.05))
    assert diff["baseline_minus_candidate_fit_m"]==pytest.approx(dict(candidate=-.2,baseline=-.15))
    cells[0]["hold"]["at_3s"]=None
    assert swap.effects(cells)["baseline_minus_candidate_arm_m"]["candidate"] is None
