import json
import pytest
from projects.manipulator import embodiment_drive_family_folds as study


def test_exact_regeneration_without_new_rollouts(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Fold evaluation must only consume existing observations")
    monkeypatch.setattr(study.focus,"audit",forbidden)
    assert study.pooled.historical.encoded(study.audit()).encode()==study.ARCHIVE.read_bytes()


def test_held_out_outcome_changes_score_only():
    key="test/adapted"
    candidates={key:{"mass_kg":1.0}}
    budgets=dict(mass_kg=1.30,requested_torque_nm=3.5,stress_pa=100000.)
    groups={name:{key:dict(mass_kg=1.,marks=[dict(status="passed",peak_requested_nm=3.,peak_stress_pa=90000.) for _ in range(count)])}
            for name,count in study.FAMILIES.items()}
    before=study.fold(groups,candidates,budgets,"gasket")
    groups["gasket"][key]["marks"][0]["peak_requested_nm"]=3.6
    after=study.fold(groups,candidates,budgets,"gasket")
    assert before["decision_sha256"]==after["decision_sha256"]
    assert before["choice"]==after["choice"]==key
    assert before["held_out_choice_score"]["status"]=="eligible" and after["held_out_choice_score"]["status"]=="ineligible"
    del groups["gasket"][key]
    missing=study.fold(groups,candidates,budgets,"gasket")
    assert missing["decision_sha256"]==before["decision_sha256"]
    assert missing["held_out_choice_score"]["passed"] is None
    assert study.fold(groups,candidates,budgets,"faceplate")["choice"] is None


def test_four_disjoint_folds_and_null_denominators():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert len(set(d["task_sha256"].values()))==4
    for name,s in d["scenarios"].items():
        for held,f in s["folds"].items():
            assert set(f["development_families"])==set(study.FAMILIES)-{held}
            if name in ("lower_stress","twenty_percent_torque_reserve"):
                assert f["choice"] is None and f["held_out_choice_score"] is None
            else:
                assert ("ak10" if name=="lower_torque" else "ak80") in f["choice"]
                assert f["held_out_choice_score"]["required"]==study.FAMILIES[held]
