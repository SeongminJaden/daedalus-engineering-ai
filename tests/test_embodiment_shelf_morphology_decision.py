import copy
import json
import pytest
from projects.manipulator import embodiment_shelf_morphology_decision as study


def test_exact_export_scope_and_coverage():
    r=study.audit()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert r["eligible"]==["short"] and r["sole_eligible"]=="short"
    assert len(set(r["designs"][0]["protocols"].values()))==1
    assert [row["metrics"] for row in r["outcomes"]["nominal_joint_start"]["rows"]]==[None]*3
    nom=r["outcomes"]["nominal_tcp_start"]["rows"]
    assert nom[0]["issued"] and set(("task_error_m","stress_pa","min_gap_mm","unclipped"))<=set(nom[0]["reasons"])
    assert all(not x["issued"] and x["checks"] is None for x in nom[1:])
    assert r["hardware_qualification"] is r["preparation_feasibility"] is None


def test_threshold_equality_missing_and_no_selection():
    s=json.loads(study.sequence.ARCHIVE.read_bytes())
    goals=[r["goal_m"] for r in s["rows"]]
    def screen(rows,caps):
        return study.screen(rows,goals,s["absolute_deadlines_s"],caps)
    r=s["rows"]
    limit=max(row["run"]["achieved_to_goal_m"] for row in r)
    assert screen(r,dict(study.CAPS,task_error_m=limit))["eligible"]
    margin=min(row["run"]["stock"]["minimum_mm"] for row in r)
    decision=study.audit(dict(study.CAPS,min_gap_mm=margin))
    assert decision["eligible"]==[] and decision["sole_eligible"] is None
    changed=copy.deepcopy(r)
    del changed[1]["run"]["metrics"]["peaks"]["stress_pa"]
    site=screen(changed,study.CAPS)["rows"][1]
    assert site["checks"]["stress_pa"] is None and "stress_pa" in site["reasons"]
    with pytest.raises(ValueError):
        screen(r[:2],study.CAPS)
    with pytest.raises(ValueError):
        screen(r,dict(study.CAPS,stress_pa=float("nan")))


def test_reject_wrong_task_lineage(monkeypatch):
    backend=study.matched.first.source.prior.bundle
    original=backend.pinned
    def wrong(path,sha):
        doc=original(path,sha)
        if path==study.joint.ARCHIVE:
            doc["source_task_id"]="other"
        return doc
    monkeypatch.setattr(backend,"pinned",wrong)
    with pytest.raises(ValueError,match="Incompatible"):
        study.audit()
