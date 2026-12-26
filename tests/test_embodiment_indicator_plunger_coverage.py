import pytest
from projects.manipulator import embodiment_indicator_plunger_coverage as study


@pytest.fixture(scope="module")
def evidence():
    return study.evidence(study.choice.ROOT)


def test_reused_tasks_have_distinct_coverage_bounds(evidence):
    both = study.screen(*evidence,2.,2,study.choice.CAPS)
    assert both["selected"] is None
    light, heavy = [both["candidates"][d] for d in ("3.60","3.66")]
    assert (light["lower"],light["upper"],light["status"]) == (1,1,"ineligible")
    assert (heavy["lower"],heavy["upper"],heavy["status"]) == (1,2,"unknown")
    assert light["plunger"]["qualified"] is False and heavy["plunger"]["qualified"] is None
    assert all(c["plunger"]["physical_metrics"] is None for c in (light,heavy))


def test_deadline_and_mass_apply_without_filling_unknown(evidence):
    for deadline,selected in [(2.,"3.60"),(1.5,"3.66"),(1.49,None)]:
        assert study.screen(*evidence,deadline,1,study.choice.CAPS)["selected"] == selected
    result = study.screen(*evidence,2.,1,dict(study.choice.CAPS,mass_kg=1.0))
    assert all(c["upper"] == 0 for c in result["candidates"].values())
    with pytest.raises(ValueError):
        study.screen(*evidence,float("nan"),1,study.choice.CAPS)


def test_tampered_target_input(tmp_path):
    (tmp_path/study.PLUNGER[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed evidence"):
        study.read(tmp_path,study.PLUNGER)
