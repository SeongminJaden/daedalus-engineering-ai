import hashlib
from pathlib import Path
from projects.manipulator import embodiment_multitask_drive_choice as study


def test_regeneration_and_pinned_decisions(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("No replay or single-task reselection")
    monkeypatch.setattr(study.gasket.experiment,"audit",forbidden)
    monkeypatch.setattr(study.historical.selection,"choose",forbidden)
    data=study.audit()
    encoded=study.historical.encoded(data).encode()
    archive=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-multitask-drive-choice-v1.json"
    assert encoded==archive.read_bytes()
    assert hashlib.sha256(encoded).hexdigest()=="5992d5eb8132b423854f6f4e4c807c49aee69035380157c6df6f971b414e7838"
    s=data["scenarios"]
    assert len(s["registered"]["pareto"])==2
    assert s["registered"]["lightest_robust_choice"]==s["registered"]["development_choice"]
    assert "ak10" in s["lower_torque"]["lightest_robust_choice"]
    assert s["lower_torque"]["development_choice_robust_status"]=="ineligible"
    assert not s["lower_stress"]["pareto"] and not s["twenty_percent_torque_reserve"]["pareto"]
    for k,row in s["lower_torque"]["scores"].items():
        if k.endswith("/frozen"):
            assert row["required_marks"]==7 and row["observed_marks"]==2
            assert "gasket/missing_episode" in row["missing"]
        else:
            assert row["passed_marks"]==row["observed_marks"]==7
            assert row["worst_observed"]["torque_nm"]["witnesses"]==[["gasket",3]]


def test_missing_episode_and_null_margin_prevent_choice():
    r=dict(status="passed",trace_sha256="test",torque_nm=3.5,stress_pa=100000)
    partial=study.assess({"faceplate":[r,r],"tooling_balls":[r,r]},1.3,dict(mass_kg=1.3,requested_torque_nm=3.5,stress_pa=100000))
    assert partial["status"]=="unassessed" and partial["observed_marks"]==4
    assert partial["worst_observed"]["torque_nm"]["margin"]==0
    assert study.frontier({"missing":partial})==[]
    complete=study.assess({k:[r]*n for k,n in study.TASKS.items()},1.3,dict(mass_kg=1.3,requested_torque_nm=3.5,stress_pa=100000))
    assert study.frontier({"a":complete,"b":complete})==["a","b"]
    assert len(complete["worst_observed"]["torque_nm"]["witnesses"])==7
