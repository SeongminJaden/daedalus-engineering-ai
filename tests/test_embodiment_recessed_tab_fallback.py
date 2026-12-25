import json
import numpy as np
from projects.manipulator import embodiment_recessed_tab_fallback as study


def test_byte_reproduction(monkeypatch):
    def refuse(*args,**kwargs):
        raise AssertionError("Evaluation attempted a fit")
    monkeypatch.setattr(study.coverage.study,"fit",refuse)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_frozen_protocol_and_training_spacing():
    d=json.loads(study.ARCHIVE.read_bytes())
    trained=study.source.radial.previous.pinned(study.coverage.study.ARCHIVE,study.coverage.ADAPTER_SHA)
    assert d["seal_sha256"]==study.source.digest([study.SHA,trained["model"],study.SPEC])
    assert d["request"]["goal_xyz"]==[.427,.180,.033] and d["nearest_grid_delta_m"]>1e-12
    goal=np.asarray(d["request"]["goal_xyz"])
    delta=goal-d["request"]["tool_xyz"]
    assert min(np.linalg.norm(delta-r["delta_m"]) for r in trained["training"])==d["training_separation"]["cube"]["delta_m"]
    assert study.distances([{"goal_m":goal.tolist(),"delta_mm":(1000*delta).tolist()}],goal,delta)["delta_m"]<1e-12
    assert set(d["training_separation"])=={"terrace_dogleg","lateral","octant","axial","cube"}


def test_abstention_and_actual_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    for m in d["modes"].values():
        if m["execution_key"] is None:
            assert m["status"] in ("abstained","excluded") and (m["decision"] or {}).get("command_m") is None
        else:
            assert all(min(g.values())>=.004 for g in d["training_separation"].values())
            result=d["executions"][m["execution_key"]]
            assert result["status"]==m["status"]
            r=result["run"]
            if r:
                assert r["trace_sha256"]==study.source.digest(r["trace"])
                assert all(r["checks"].values())==r["passed"]
                assert all(r["trace"][0][k]==v for k,v in d["start"].items())
