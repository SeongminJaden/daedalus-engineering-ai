import copy
import json
import pytest
from projects.manipulator import embodiment_detour_observed_choice as study

BUDGETS=dict(tracking_m=.001,requested_nm=4.,stress_pa=100000.,displacement_m=.5e-6,min_gap_mm=0.)


def test_archive_and_rejected_witnesses():
    r=study.report()
    assert json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n"==study.REPORT.read_text()
    empty,loaded,unknown=r["decisions"]
    assert empty["ranked_eligible"]==[[study.package.ZERO]]
    assert loaded["status"]=="all_observed_rejected" and len(loaded["candidates"])==3
    assert all("first.requested_nm" in c["failed"] and "first.stress_pa" in c["failed"] for c in loaded["candidates"])
    assert loaded["ranked_eligible"]==unknown["ranked_eligible"]==[]
    assert unknown["status"]=="unobserved_payload" and unknown["candidates"]==[]


def test_boundary_missing_and_deadline():
    _,rows=study.read_verified(study.package.ROOT)
    row=rows[0]
    tight={k:(min if k=="min_gap_mm" else max)(s[v] for s in row["phases"]) for k,v in study.FIELDS.items()}
    assert study.assess(row,4.,tight)["status"]=="eligible"
    assert "scheduled_completion_after_deadline" in study.assess(row,3.999,tight)["failed"]
    missing=copy.deepcopy(row)
    missing["phases"][1]["peak_stress_pa"]=None
    out=study.assess(missing,4.,tight)
    assert out["status"]=="unassessed" and out["missing"]==["hold.stress_pa"]
    out=study.decide(study.GROUP,0,4.625,dict(BUDGETS,min_gap_mm=None))
    assert out["status"]=="insufficient_evidence" and not out["ranked_eligible"]


def test_group_mismatch_and_tampering(tmp_path):
    with pytest.raises(ValueError,match="Unknown task/seed group"):
        study.decide("unregistered",0.,4.625,BUDGETS)
    for suffix in (".jsonl","-manifest.json"):
        name=study.package.STEM+suffix
        (tmp_path/name).write_bytes((study.package.ROOT/name).read_bytes())
    with (tmp_path/(study.package.STEM+".jsonl")).open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError,match="Unexpected package digest"):
        study.decide(study.GROUP,0.,4.625,BUDGETS,root=tmp_path)
