import pytest
from projects.manipulator import embodiment_grating_schedule_choice as study


def test_budget_boundary_and_donor_failures():
    data = study.evidence()
    for deadline in (2.,2.499999):
        d = study.select(data,deadline)
        assert d["selected_ticks"] is None
        assert list(d["options"][0]["failed_gates"].values()) == [["requested"],["requested"]]
        assert d["options"][1]["simulation"]=="passed"
    assert study.select(data,2.5)["selected_ticks"]==80
    with pytest.raises(ValueError):
        study.select(data,float("nan"))


def test_missing_unknown_duplicate_and_tampering(tmp_path):
    data = study.evidence()
    prior = data["rows"][80].pop()
    d = study.select(data,3.)
    assert d["selected_ticks"] is None and d["options"][1]["missing_donors"]==[prior["donor"]]
    data["rows"][80].append(prior)
    prior["checks"].pop("terminal_joint")
    assert study.select(data,3.)["options"][1]["simulation"]=="unknown"
    data["rows"][80].append(prior)
    with pytest.raises(ValueError):
        study.select(data,3.)
    (tmp_path / study.SHORT[0]).write_text("{}")
    with pytest.raises(ValueError,match="digest"):
        study.evidence(tmp_path)
