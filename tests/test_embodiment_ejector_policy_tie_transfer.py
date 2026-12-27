import pytest
from projects.manipulator import embodiment_ejector_policy_tie_transfer as study


def test_development_ties_and_heldout_denominator():
    d=study.report()
    rows=d["receipt"]["body"]
    assert rows["tied"]==[("3.59","frozen"),("3.59","combined")]
    assert rows["selected"]["policy"]=="frozen"
    frozen,combined=d["target"]["candidates"][:2]
    assert (frozen["passed_count"],combined["passed_count"])==(1,2)
    assert combined["denominator"]==3
    assert frozen["cells"]["height_95"]["status"]=="abstained"
    assert combined["cells"]["height_45"]["passed"] is None
    assert d["target"]["unique_target_runs"]==4


def test_no_target_selection_or_duplicated_trace():
    data=study.archive.read(study.archive.ROOT,study.SOURCE)["evidence"]
    with pytest.raises(ValueError,match="ejector-only"):
        study.seal(study.project(data,["ejector","height_95"]))
    receipt=study.seal(study.project(data,["ejector"]))
    test=study.project(data,study.TARGETS)
    test[0]["cells"]["lattice"]=None
    assert study.score(receipt,test)["candidates"][0]["cells"]["lattice"]["status"]=="missing"
    test[0]["cells"]["lattice"]=study.project(data,["ejector"])[0]["cells"]["ejector"]
    with pytest.raises(ValueError,match="Trace reused"):
        study.score(receipt,test)
