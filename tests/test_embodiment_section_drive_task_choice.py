import pytest
from projects.manipulator import embodiment_section_drive_task_choice as choice


def test_observed_factorial_and_missing_combination():
    report = choice.report()
    nominal, reserve = report["choices"]
    assert nominal["selected"] == "ak70_3.5_mm"
    assert reserve["selected"] is None
    assert nominal["options"]["ak70_3.0_mm"]["missing_tasks"] == ["encoder","drain"]
    assert reserve["options"]["ak70_3.5_mm"]["failures"] == {"encoder":["requested_torque_cap"]}
    assert report["options"]["ak80_3.0_mm"]["evidence"]["encoder"]["dynamic"] is None


def test_missing_evidence_cannot_support_selection():
    options = {"x":dict(design={"mass_kg":.8}, evidence={"encoder":None})}
    assert choice.choose(options,choice.TASKS,3.70)["selected"] is None
    with pytest.raises(ValueError):
        choice.choose(options,("drain","drain"),3.70)
    with pytest.raises(ValueError):
        choice.choose(options,choice.TASKS,3.71)


def test_tampered_section_source(tmp_path):
    (tmp_path / choice.PREVIOUS[0]).write_text("{}")
    with pytest.raises(ValueError, match="Changed source"):
        choice.report(tmp_path)
