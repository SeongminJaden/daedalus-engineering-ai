import copy
import pytest
from projects.manipulator import embodiment_grouped_lineage_split as study


def test_cross_export_folds_preserve_trace_isolation_and_expose_shared_release():
    p=study.audit()
    rows={r["id"]:r for r in p["records"]}
    assert len(rows)==12 and len(p["fixture_and_task_trace"]["folds"])==4
    assert not p["training_permitted"]
    for f in p["fixture_and_task_trace"]["folds"]:
        def traces(ids):
            return {h for i in ids for _,h in rows[i]["marks"] if h}
        assert not traces(f["development_ids"]) & traces(f["evaluation_ids"])
        assert len(f["shared_release_sha256"])==2
    strict=p["also_independent_commissioning"]
    assert strict["folds"]==[] and strict["components"]==[sorted(rows)]


def test_cross_family_shared_execution_joins_transitively_and_is_order_independent():
    rows=study.records(study.files.choice.ROOT)
    rows=copy.deepcopy(rows[:3])
    for i,r in enumerate(rows):
        r["family"]=str(i)
        r["marks"]=[("passed",format(i,"064x"))]
    rows[1]["marks"].append(rows[0]["marks"][0])
    rows[2]["marks"].append(rows[1]["marks"][0])
    result=study.grouped(rows,False)
    assert result["components"]==[sorted(r["id"] for r in rows)]
    assert result==study.grouped(rows[::-1],False)
    rows[0]["marks"]=[("passed",None)]
    with pytest.raises(ValueError,match="Missing execution"):
        study.grouped(rows,False)
