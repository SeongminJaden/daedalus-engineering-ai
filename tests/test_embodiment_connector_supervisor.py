import json
import pytest
from projects.manipulator import embodiment_connector_supervisor as study


def test_failed_policy_motion_is_never_retried():
    decision = dict(status="issued",command_m=[0.,0.,0.])
    seen = []
    def run(d):
        seen.append(d)
        return dict(status="failed",decision=d,ik={},run={"passed":False})
    out = study.dispatch(None,decision,decision,None,run)
    assert seen == [decision]
    assert out["supervisor"] is out["octant"] is out["baseline"]


def test_translated_prior_displacement_is_rejected():
    bank = study.edge.exclusions([dict(request=dict(tool_xyz=[.3,.2,.1],goal_xyz=[.32,.24,.11]))])
    with pytest.raises(ValueError,match="Overlapping"):
        study.edge.reject_overlap([.42,.24,.11],[.4,.2,.1],bank)


def test_exact_report_without_fitting(monkeypatch):
    monkeypatch.setattr(study.edge.learned,"fit",lambda *_: pytest.fail("Unexpected fit"))
    result = study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert result["goals_m"]=={"center_mark":[.456,.186,.026],"keyway":[.459,.201,.025],"outer_tab":[.48,.215,.04]}
    for part,c in result["cases"].items():
        used = set()
        for name,site in c["sites"].items():
            assert site["request"]["goal_xyz"]==result["goals_m"][name]
            for mode,r in site["modes"].items():
                key = r["execution_sha256"]
                if key:
                    run = c["executions"][key]
                    used.add(key)
                    assert study.source.digest(run)==key
                    assert all(run["trace"][0][f]==c["start"][f] for f in study.edge.prior.commission.STATE)
                    assert run["checks"]["tracking"]==(run["terminal_error_m"]<=result["limits"]["goal_limit_m"])
                if mode=="supervisor" and r["decision"].get("branch")=="deterministic_teacher_fallback":
                    assert site["modes"]["octant"]["status"]=="abstained"
                    assert r["decision"]["teacher_sha256"]==result["teacher_sha256"]
        assert used==set(c["executions"])
        for mode in study.MODES:
            rows = result["decisions"][mode]["rows"][part]
            assert rows["denominator"]==3 and rows["passes"]==sum(r["status"]=="eligible" for r in c["site_summaries"][mode].values())
