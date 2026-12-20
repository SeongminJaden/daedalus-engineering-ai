import pytest

from projects.manipulator import embodiment_wall_profile_tolerance as study


def test_explicit_lower_nominal_upper_and_witness():
    evidence = study.single.checkpoint()
    result = study.select(evidence, [(5.96, .02)])
    scenario, = result["candidates"]
    assert result["selected_scenarios"] == [dict(nominal_wall_mm=5.96, tolerance_mm=.02)]
    assert [(s["wall_mm"], s["roles"]) for s in scenario["samples"]] == [
        (5.94, ["lower"]), (5.96, ["nominal"]), (5.98, ["upper"])]
    assert scenario["nominal_forearm_mass_kg"] == next(
        r["metrics"]["forearm_mass_kg"] for r in evidence["records"] if r["wall_mm"] == 5.96)
    for constraint in scenario["constraints"].values():
        assert constraint["witnesses"][0]["wall_mm"] == 5.94
        assert constraint["signed_margin"] > 0


def test_missing_nominal_and_lighter_unknown():
    result = study.select(study.single.checkpoint(), [(5.95, .01), (5.96, .02)])
    assert result["status"] == "unknown" and not result["selected_scenarios"]
    assert result["lightest_verified_scenarios"] == [dict(nominal_wall_mm=5.96, tolerance_mm=.02)]
    assert [s["status"] for s in result["candidates"][0]["samples"]] == ["feasible", "unknown", "feasible"]


def test_infeasible_witness_despite_missing_endpoint():
    r = study.select(study.single.checkpoint(), [(5.94, .02)], min_stiffness_margin_nm_rad=40000)
    assert r["status"] == "infeasible"
    candidate, = r["candidates"]
    assert candidate["samples"][0]["unknowns"][0]["reason"] == "unsupported_wall"
    assert candidate["constraints"]["effective_margin_nm_rad"]["signed_margin"] < 0


def test_ties_and_zero_tolerance():
    d = study.single.checkpoint()
    for r in d["records"]:
        r["metrics"]["peak_displacement_m"] = 1e-6
    report = study.select(d, [(5.96, 0), (5.96, .02)])
    assert len(report["selected_scenarios"]) == 2
    zero, full = report["candidates"]
    assert zero["samples"][0]["roles"] == ["lower", "nominal", "upper"]
    assert len(zero["constraints"]["peak_displacement_um"]["witnesses"]) == 8
    assert len(full["constraints"]["peak_displacement_um"]["witnesses"]) == 24


@pytest.mark.parametrize("args", [[], [(5.96, -1)], [(1, 1)], [(5.96, float("nan"))], [(5.96, .02)] * 2])
def test_invalid(args):
    with pytest.raises(ValueError):
        study.select(study.single.checkpoint(), args)


def test_missing_station_trial_withholds_nominal_scenario():
    data = study.single.checkpoint()
    data["records"].pop(0)
    result = study.select(data, [(5.96, .02)])
    assert result["status"] == "unknown"
    assert result["candidates"][0]["samples"][0]["unknowns"][0]["trial"]["station"] == "panel_rows-01"
