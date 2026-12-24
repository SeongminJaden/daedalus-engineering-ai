import pytest
from projects.manipulator import embodiment_panel_support_decision as decision


def parents():
    policy = dict(checkpoint_sha256="frozen",adapter_sha256="adapter",split="development")
    runs = [dict(cap_nm=cap,stop=None,completed=True,terminal_error_m=.001,
                 peaks={k:{k:v} for k,v in decision.LIMITS.items() if k != "terminal_error_m"})
            for cap in (4.,3.)]
    row = dict(design="short",method="teacher",design_sha256="design",source_row_id="r",
               request_sha256="req",source_status="converged",results=runs)
    support = dict(lineage=dict(policy,goal_m=[1,0,0],policy_sha256="source",source_sha256="quintic"),cases=[row])
    corners = [dict(row,index=i,goal_m=[0,i,0],runs=[{"beam":r} for r in runs]) for i in (0,1)]
    panel = dict(options=[dict(row,cases=corners)],lineage=dict(policy,policy_source_sha256="source"),
                 source_sha256="quintic",task_sha256="panel")
    return support,panel


def test_inclusive_coverage_and_no_substitution():
    s,p = parents()
    output = decision.decide(s,p)
    assert all(d["nondominated"] == ["short/teacher"] for d in output["decisions"])
    p["options"][0]["cases"][0]["runs"] = None
    d = decision.decide(s,p)["decisions"][0]
    row = d["candidates"][0]
    assert (row["status"],row["pass_count"],row["assessed_count"],row["worst"]) == ("unassessed",2,2,None)
    assert [g["goal_m"] for g in row["goals"]] == [[1,0,0],[0,0,0],[0,1,0]]
    assert d["nondominated"] == []


def test_identity_and_file_hash_refusal(tmp_path):
    s,p = parents()
    p["options"][0]["design_sha256"]="different"
    with pytest.raises(ValueError,match="design"):
        decision.decide(s,p)
    p["lineage"]["checkpoint_sha256"]="different"
    with pytest.raises(ValueError,match="lineage"):
        decision.decide(s,p)
    path=tmp_path/"report"
    path.write_text("{}")
    with pytest.raises(ValueError,match="hash"):
        decision.study(path,path)


def test_pareto_keeps_ties_and_tradeoffs_only_among_passing():
    def row(name, vals, status="pass"):
        return dict(id=name,status=status,worst=dict(zip(decision.LIMITS,vals,strict=True)))
    rows=[row("A",(1,2,2)),row("B",(1,2,2)),row("C",(2,1,2)),row("D",(2,2,2)),
          row("E",(0,0,0),"fail")]
    assert decision.frontier(rows) == ["A","B","C"]
