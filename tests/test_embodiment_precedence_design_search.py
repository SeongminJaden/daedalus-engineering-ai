import pytest
from projects.manipulator import embodiment_precedence_design_search as study


def test_precedence_time_and_constraint_tradeoff():
    d=study.report()
    choices=d["decisions"]
    assert choices["mandatory_high_first"]["selected_plan"] is None
    assert choices["short_deadline"]["selected_plan"] is None
    for context,wall in (("unordered","3.59"),("unordered_reserve","3.61")):
        p=d["plans"][choices[context]["selected_plan"]]
        assert (p["wall_mm"],p["order"],p["method"])==(wall,study.ORDERS[1],"combined_entry_isotropic_suffix")


def test_missing_executions_prevent_selection():
    plans=study.inventory()
    for p in plans:
        if p["legs"] and p["method"]=="combined_entry_isotropic_suffix":
            p["legs"][1]["trace"]=None
    assert study.choose(plans,study.ORDERS,4,92000)["selected_plan"] is None
    with pytest.raises(ValueError):
        study.choose(plans,["unregistered"],4,92000)
