import json
import pytest

from projects.manipulator import embodiment_octant_fixture_edge as study


def test_reject_goal_and_translated_displacement_overlap():
    bank = study.exclusions([{"request":dict(tool_xyz=[0.,0.,0.],goal_xyz=[.1,.2,.3])},{"delta_mm":[4.,5.,6.]}])
    for goal,tool in (([.1,.2,.3],[1,2,3]),([1.1,1.2,1.3],[1,1,1]),([1.004,1.005,1.006],[1,1,1])):
        with pytest.raises(ValueError,match="Overlapping"):
            study.reject_overlap(goal,tool,bank)
    study.reject_overlap([.01,.02,.03],[0.,0.,0.],bank)


def test_abstention_never_runs_ik_or_plant():
    result = study.execute(None,None,None,dict(command_m=None),None,None,None)
    assert result["status"]=="abstained" and result["ik"] is result["run"] is None


def test_roundtrip_and_complete_site_roster(monkeypatch):
    def reject_fit(*args,**kwargs):
        pytest.fail("Held-out evaluation must not fit a model")
    monkeypatch.setattr(study.learned,"fit",reject_fit)
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert report["goals_m"]=={"upper_lug":[.458,.192,.029],"lower_lug":[.441,.169,.012],"far_lug":[.47,.2,.036]}
    for part,c in report["cases"].items():
        for label in ("baseline","octant"):
            row = report["decisions"][label]["rows"][part]
            assert row["denominator"]==3
            assert row["passes"]==sum(s["status"]=="eligible" for s in c["site_summaries"][label].values())
        for name,s in c["sites"].items():
            assert s["request"]["goal_xyz"]==report["goals_m"][name]
            for task in (s["baseline"],s["octant"]):
                if task and task["run"]:
                    run = task["run"]
                    assert all(run["trace"][0][k]==c["start"][k] for k in study.prior.commission.STATE)
                    assert run["checks"]["tracking"] == (run["terminal_error_m"]<=report["limits"]["goal_limit_m"])
