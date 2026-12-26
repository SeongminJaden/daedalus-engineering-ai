import pytest
from projects.manipulator import embodiment_triangular_context_policy as p


def test_canonical_counterfactual():
    x=p.audit()
    assert p.selection.dataset.encoded(x).encode()==p.ARCHIVE.read_bytes()
    assert x["binding"]["spec"]["fixed_wall"]=="3.5"
    assert x["evaluation"]["context_count"]==5
    assert x["evaluation"]["unique_evaluation_marks"]==6
    assert x["evaluation"]["counts"]["fixed"]==dict(passed=3,failed=2,no_choice=0,unassessed=0)
    assert x["evaluation"]["counts"]["contextual"]==dict(passed=4,failed=0,no_choice=1,unassessed=0)


def test_missing_candidate_and_leakage():
    dev=p.selection.checked_rows("development")
    ev=p.selection.checked_rows("evaluation")
    plan=p.bind(dev)
    thin=[r for r in ev if r["wall_mm"]=="3.5"]
    scores=p.compare(plan,thin)["scores"]
    assert scores["contextual"]["stress_reserve"]["status"]=="unassessed"
    assert scores["fixed"]["stress_reserve"]["status"]=="failed"
    assert p.bind(dev)==plan
    with pytest.raises(ValueError,match="split"):
        p.bind(dev+ev[:1])


def test_no_eligible_development_choices_and_tamper():
    plan=p.bind([])
    assert plan["spec"]["fixed_wall"] is None
    assert p.compare(plan,[])["counts"]["fixed"]["no_choice"]==5
    plan["spec"]["fixed_wall"]="4.0"
    with pytest.raises(ValueError,match="seal"):
        p.compare(plan,[])


def test_resealed_mapping_rejected():
    plan=p.bind(p.selection.checked_rows("development"))
    plan["spec"]["fixed_wall"]="4.0"
    plan["seal_sha256"]=p.choice.digest(plan["spec"])
    with pytest.raises(ValueError,match="pinned development"):
        p.score_bound(plan,p.selection.checked_rows("evaluation"))
