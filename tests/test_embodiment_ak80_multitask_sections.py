import pytest
from projects.manipulator import embodiment_ak80_multitask_sections as study


def test_source_authentication_and_selection_without_drain(tmp_path):
    for ref in study.SECTIONS.values():
        path = tmp_path / ref[0]
        path.symlink_to(study.fmt.ROOT / ref[0])
    _, _, _, receipt = study.encoder_only(tmp_path)
    assert receipt["selected"] is None
    (tmp_path / study.DRAIN[0]).write_text("{}")
    assert study.encoder_only(tmp_path)[-1] == receipt
    with pytest.raises(ValueError, match="Changed source"):
        study.report(tmp_path)


def test_observed_censoring_and_decisions():
    result = study.report()
    assert result["frozen_transfer"] is None and result["mandatory_pair"]["selected"] is None
    assert result["drain_only"]["selected"] == "3.0_mm"
    thin, thick = result["rows"]["encoder"].values()
    assert thin["dynamic"] is None and thin["failed_gates"] == ["target_static.stress"]
    assert thick["dynamic"] and thick["failed_gates"] == ["torque_budget"]
    evidence = {"drain":result["rows"]["drain"]}
    incomplete = study.choose(("encoder","drain"), evidence, result["design_mass_kg"])
    assert incomplete["selected"] is None and incomplete["states"]["3.0_mm"]["encoder"] == "unknown"
