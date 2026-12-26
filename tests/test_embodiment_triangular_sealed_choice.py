import copy
import pytest
from projects.manipulator import embodiment_triangular_sealed_choice as s


def test_byte_reproduction_and_sealed_choices():
    data=s.audit()
    assert s.dataset.encoded(data).encode()==s.ARCHIVE.read_bytes()
    assert {k:r["wall"] for k,r in data["selection"]["payload"]["choices"].items()}=={
        "registered":"3.5","mass_reserve":"3.5","torque_reserve":"3.5","stress_reserve":"4.0","combined_reserves":None}


def test_heldout_mutation_cannot_reselect():
    dev=s.checked_rows("development")
    ev=s.checked_rows("evaluation")
    seal=s.select(dev)
    old=copy.deepcopy(seal)
    row=next(r for r in ev if r["wall_mm"]=="3.5")
    row["outcome"]["status"]="abstained"
    row["outcome"]["metrics"]=None
    assert s.evaluate(seal,ev)["scores"]["registered"]["status"]=="failed"
    assert s.select(dev)==seal==old
    with pytest.raises(ValueError,match="split"):
        s.select(dev+ev[:1])
    assert s.evaluate(seal,[])["scores"]["registered"]["status"]=="unassessed"


def test_resealed_forgery_rejected():
    seal=s.select(s.checked_rows("development"))
    seal["payload"]["choices"]["registered"]["wall"]="4.0"
    seal["seal_sha256"]=s.choice.digest(seal["payload"])
    with pytest.raises(ValueError,match="pinned development"):
        s.score_sealed(seal)
