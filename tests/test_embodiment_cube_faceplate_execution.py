import json
import numpy as np
import pytest
from projects.manipulator import embodiment_cube_faceplate_execution as study


def test_exact_regeneration_without_fit(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Evaluation must load the sealed cube")
    monkeypatch.setattr(study.cube,"fit",forbidden)
    data=study.audit()
    assert (json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_command_parity_and_own_release():
    data=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.cube.ARCHIVE.read_bytes())
    assert data["model_sha256"]==study.source.digest(parent["model"])
    for part,c in data["tasks"]["faceplate"]["cases"].items():
        control=parent["faceplate_diagnostic"][part]
        for mode,key in (("frozen","original"),("adapted","adapted")):
            start=c["modes"][mode]["legs"][0]
            assert start["outcome"]["decision"]==control[key]
            assert study.source.digest(start["start"])==control["start_sha256"]
            assert c["commissioning_traces"]==parent["cases"][part]["commissioning_traces"]
        assert data["tasks"]["tooling_balls"]["cases"][part]["start_sha256"]==control["start_sha256"]


def test_distinct_goals_denominator_and_achieved_handoff():
    data=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.cube.ARCHIVE.read_bytes())
    assert data["tasks"]["tooling_balls"]["goals_m"]==[[.451,.173,.024],[.458,.182,.020]]
    assert data["tasks"]["faceplate"]["split"]!=data["tasks"]["tooling_balls"]["split"]
    for task in data["tasks"].values():
        for c in task["cases"].values():
            keys=set()
            for report in c["modes"].values():
                first,second=report["legs"]
                if first["status"]=="passed":
                    assert second["start"]=={k:first["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}
                else:
                    assert second["status"]=="blocked" and second["outcome"] is None
                for leg in (first,second):
                    out=leg["outcome"]
                    if not out:
                        continue
                    req=out["request"]
                    actual=study.cube.separation(parent["train_rows"],req["goal_xyz"],np.subtract(req["goal_xyz"],req["tool_xyz"]))
                    assert out["training_separation"]==actual
                    if out["run"]:
                        keys.add(out["execution_key"])
                        assert study.source.digest(out["run"]["trace"])==out["run"]["trace_sha256"]
            assert len(keys)==c["unique_executions"]
