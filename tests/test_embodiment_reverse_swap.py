import pytest

from projects.manipulator import embodiment_reverse_swap as pilot


@pytest.mark.parametrize("label",["known_payload","candidate_fit"])
def test_assignment_uses_baseline_history_and_changes_hold_only(monkeypatch,label):
    controls = pilot.half_step_cases()
    base = controls["baseline"]
    seen = []
    def digest(rows):
        if rows:
            seen.append(rows)
            return base["fit"]["raw_history_sha256"]
        return "empty"
    monkeypatch.setattr(pilot,"history_digest",digest)
    def fake(arm,design,sub,limit,**options):
        assert design["design_sha256"]==base["design_sha256"]
        assert options["actual_payload_kg"]==.55 and options["terminal_hold_updates"]==192
        assert options["observation_delay_updates"]==1 and options["plant_substeps"]==2
        mass = options["hold_mass_estimator"](list(range(191)))
        assert seen==[list(range(142,191))]
        assert mass==(.55 if label=="known_payload" else controls["candidate"]["fit"]["mass_kg"])
        return dict(control_trace=[],status="sampled_joint_travel_violation",elapsed_s=2.3,
                    stop_joints=["j2"],clip_steps=[1]*6,peak_requested_nm=[11.]*6)
    monkeypatch.setattr(pilot,"replay",fake)
    monkeypatch.setattr(pilot,"score",lambda *a:dict(transfer=base["transfer"],criterion=dict(ever_qualified=False),at_4s=None))
    row = pilot.intervention(label)
    assert row["transfer_matches_baseline"] and row["stop_joints"]==["j2"]
    assert not row["passed_sampled_task"] and row["minimum_torque_margin_nm"]==-1.


def test_changed_eligible_history_rejected_before_substitution(monkeypatch):
    def fake(*args,**kw):
        kw["hold_mass_estimator"]([])
    monkeypatch.setattr(pilot,"replay",fake)
    with pytest.raises(ValueError,match="eligible pre-fit"):
        pilot.intervention("known_payload")
