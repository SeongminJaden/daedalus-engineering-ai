import pytest

from projects.manipulator import embodiment_annular_tare_identification as study


@pytest.mark.parametrize("reading,error,builds,choice", [
    (".304", "0", ["low_preload"], "0.002"), (".336", "0", ["high_preload"], "0.005"),
    (".320", ".016", ["high_preload", "low_preload"], "0.002"),
    (".319999999999999999999999999999999", ".016", ["low_preload"], "0.002"),
    (".320000000000000000000000000000001", ".016", ["high_preload"], "0.005"),
    (".316", ".020", ["high_preload", "low_preload"], "0.002"),
    (".324", ".020", ["high_preload", "low_preload"], "0.002"),
    (".320", ".015999", [], None), (".37", ".02", [], None)])
def test_exact_closed_identification(reading, error, builds, choice):
    result = study.decision(reading, error)
    assert result["compatible_builds"] == builds and result["selected_step_nm"] == choice
    fixed = result["fixed_without_observation"]
    assert fixed["selected_step_nm"] == "0.002"
    assert fixed["options"]["0.005"]["failed_ids"] == ["low_preload/0.005/0.300"]
    if not builds:
        assert result["conditioned"] is None and result["status"] == "unsupported_observation"


def test_independent_bias_interval_and_whole_group():
    result = study.decision(".320", ".016", "0", ".001")
    assert result["status"] == "ambiguous"
    assert result["selected_step_nm"] == "0.005"
    assert result["group"] == result["conditioned"]["scope"] == result["fixed_without_observation"]["scope"]
    assert result["conditioned"]["interval_nm"] == result["fixed_without_observation"]["interval_nm"]


@pytest.mark.parametrize("reading,error", [(".320","-.001"), ("NaN","0"), ("0","Infinity"), ("bad",".015")])
def test_reject_invalid_input(reading,error):
    with pytest.raises(ValueError):
        study.decision(reading,error)
