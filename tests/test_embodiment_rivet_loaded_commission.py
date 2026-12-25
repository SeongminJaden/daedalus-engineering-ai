import json
import pytest
from projects.manipulator import embodiment_rivet_loaded_commission as study


def test_regeneration_without_refitting(monkeypatch):
    def forbidden(*args):
        pytest.fail("No fitting at commissioning or evaluation")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_loaded_commissioning_and_release_lineage():
    d=json.loads(study.ARCHIVE.read_text())
    archived=json.loads(study.commission.ARCHIVE.read_text())
    baseline=archived["cases"][next(k for k in archived["cases"] if "ak10" in k)]
    assert d["cases"]["3.5"]["release"]==baseline["release"]
    assert d["cases"]["3.5"]["movement"]==baseline["movement"]
    for c in d["cases"].values():
        if c["hold"] is not None:
            for k in study.rail.STATE:
                assert c["movement"]["trace"][-1][k]==c["hold"]["trace"][0][k]
        if c["release"] is not None:
            assert c["release_sha256"]!=c["conditional_release_sha256"]
            assert c["legs"][0]["start"]==c["release"]=={k:c["hold"]["trace"][-1][k] for k in study.rail.STATE}
        else:
            assert all(r["status"]=="blocked" and r["run"] is None for r in c["legs"])
        if c["legs"][0]["status"]=="passed":
            assert c["legs"][1]["start"]=={k:c["legs"][0]["run"]["trace"][-1][k] for k in study.rail.STATE}


def test_terminal_rejects_invalid_or_failed_phase():
    phase={"trace":[{}],"checks":{"completed":False}}
    phase["trace_sha256"]=study.source.digest(phase["trace"])
    assert study.terminal(phase,("completed",)) is None
    assert study.terminal(None,("completed",)) is None
    phase["trace_sha256"]="mistyped"
    with pytest.raises(ValueError,match="trace"):
        study.terminal(phase,("completed",))


def test_route_selection_uses_task_stress_after_both_marks():
    report = json.loads(study.ARCHIVE.read_text())
    assert report["eligible_walls"] == []
    assert set(report["cases"]) == {"3.5", "4.0"}
    for case in report["cases"].values():
        assert [leg["status"] for leg in case["legs"]] == ["passed", "passed"]
        peak = max(leg["run"]["stress_pa"] for leg in case["legs"])
        assert peak == case["route_evidence"]["peak_observed_stress_pa"]
        assert report["route_stress_budget_pa"] < peak <= 100000
        assert case["route_evidence"]["reasons"] == ["stress_budget"]
