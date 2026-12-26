from collections import Counter
import json
import pytest
from projects.manipulator import embodiment_four_hole_plate as study


def test_reproduction_without_training(monkeypatch):
    def deny(*a,**k):
        raise AssertionError("No fitting during evaluation")
    monkeypatch.setattr(study.coverage.study,"fit",deny)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_plate_roster_and_handoff():
    d=json.loads(study.ARCHIVE.read_bytes())
    dev=study.source.radial.previous.pinned(study.panel.ARCHIVE,study.previous.SHA)
    families=dev["cases"][study.SPEC["drive"]]["families"]
    assert set(map(tuple,study.sites().values()))=={(x,y,.0305) for x in (.438,.466) for y in (.168,.192)}
    starts=set()
    for origin,cases in d["cases"].items():
        assert set(cases)==set(study.sites())
        state=study.achieved_start(families[origin])
        starts.add(study.source.digest(state))
        for site,r in cases.items():
            assert r["start"]==state and r["request"]["goal_xyz"]==study.sites()[site]
            assert r["approach_trace_sha256"]==families[origin]["legs"][-1]["outcome"]["run"]["trace_sha256"]
    assert len(starts)==2
    f=families["gauge_strip"]
    f["legs"][-1]["outcome"]["run"]["trace_sha256"]="bad"
    with pytest.raises(ValueError):
        study.achieved_start(f)
    f["legs"][-1]["status"]="failed"
    assert study.achieved_start(f) is None


def test_all_policy_outcomes():
    d=json.loads(study.ARCHIVE.read_bytes())
    rows=[r for cases in d["cases"].values() for r in cases.values()]
    assert d["denominator_per_policy"]==len(rows)==8
    for mode in ("frozen","adapted"):
        assert Counter(r["modes"][mode]["status"] for r in rows)==d["totals"][mode]
        for r in rows:
            m=r["modes"][mode]
            if m["execution_key"] is None:
                assert m["status"] in ("excluded","abstained","blocked_approach")
            else:
                assert all(min(v.values())>=.004 for v in r["training_separation"].values())
                out=r["executions"][m["execution_key"]]
                assert m["status"]==out["status"]
                if out["run"]:
                    assert study.source.digest(out["run"]["trace"])==out["run"]["trace_sha256"]
                    assert out["run"]["passed"]==all(out["run"]["checks"].values())
