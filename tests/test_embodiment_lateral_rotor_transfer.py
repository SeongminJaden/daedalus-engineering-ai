import pytest

from projects.manipulator import embodiment_lateral_rotor_transfer as study


def test_abstention_preserves_all_unobserved_controls():
    result = study.evaluate(None,None,list(study.GOAL_M),{"command_m":None},.23,{})
    assert result["status"] == "policy_abstained"
    assert result["ik"] is None and all(v is None for v in result["runs"].values())


def test_reject_development_target(monkeypatch):
    monkeypatch.setattr(study,"GOAL_M",(.451,.202,.021))
    with pytest.raises(ValueError,match="target separation"):
        study.audit()


def test_matched_inputs_and_gates():
    report = study.audit()
    assert report["task"]["goal_m"] == [.45,.156,.02]
    assert report["status"] == "evaluated" and report["commissioning_with_rotor"] is None
    runs = report["runs"]
    assert runs["ak80_original"]["plant_inertia_kg_m2"] == runs["ak80_compensated"]["controller_inertia_kg_m2"]
    initial = runs["zero"]["trace"][0]
    for r in runs.values():
        for key in ("q_rad","qd_rad_s","reference_q_rad"):
            assert r["trace"][0][key] == initial[key]
        assert [t["reference_q_rad"] for t in r["trace"]] == [t["reference_q_rad"] for t in runs["zero"]["trace"]]
        assert len(r["beam"]) == 32 and r["terminal_error_m"] == r["trace"][-1]["error_m"]
        assert r["checks"]["tracking"] == (r["terminal_error_m"]<=report["limits"]["goal_limit_m"])
        assert r["checks"]["stress_pa"] == (max(s["stress_pa"] for s in r["beam"])<=report["limits"]["stress_limit_pa"])
        assert r["passed"] == all(r["checks"].values())
