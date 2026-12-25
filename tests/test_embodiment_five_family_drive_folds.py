import json

import pytest

from projects.manipulator import embodiment_five_family_drive_folds as study


def test_regenerates_without_policy_or_simulation(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Offline fold analysis attempted simulation or fitting")

    monkeypatch.setattr(study.collar.experiment, "audit", forbidden)
    monkeypatch.setattr(study.collar.experiment.cube, "fit", forbidden)
    assert study.encoded(study.audit()).encode() == study.ARCHIVE.read_bytes()


def test_held_out_changes_score_only_and_missing_stays_unknown():
    data = json.loads(study.ARCHIVE.read_bytes())
    key = "cubemars_ak10_9_v2_kv60/adapted"
    groups = data["observations"]
    budgets = data["scenarios"]["lower_torque"]["budgets"]

    def evaluate():
        return study.fold(groups, data["candidates"], budgets, "locking_collar")

    before = evaluate()
    assert before["held_out_choice_score"]["reasons"] == ["mark_2_peak_requested_nm"]
    groups["locking_collar"][key]["marks"][1]["peak_requested_nm"] = 3.499
    after = evaluate()
    assert after["held_out_choice_score"]["status"] == "eligible"
    del groups["locking_collar"][key]
    missing = evaluate()
    assert missing["held_out_choice_score"]["status"] == "unassessed"
    assert missing["held_out_choice_score"]["passed"] is None
    assert before["decision_sha256"] == after["decision_sha256"] == missing["decision_sha256"]
    assert before["choice"] == after["choice"] == missing["choice"] == key


def test_roster_and_fixed_budget_denominators():
    data = json.loads(study.ARCHIVE.read_bytes())
    assert len(set(data["task_groups"].values())) == 5
    for name, scenario in data["scenarios"].items():
        for held, f in scenario["folds"].items():
            assert set(f["development"]) == set(study.FAMILIES) - {held}
            if name in ("registered", "lighter_mass"):
                assert "ak80" in f["choice"] and f["held_out_choice_score"]["status"] == "eligible"
            elif name == "lower_torque" and held == "locking_collar":
                assert "ak10" in f["choice"] and f["held_out_choice_score"]["status"] == "ineligible"
            else:
                assert f["choice"] is None and f["held_out_choice_score"] is None
            if held != "locking_collar":
                assert f["development_scores"]["cubemars_ak80_64_kv80/frozen"]["locking_collar"]["status"] == "unassessed"
