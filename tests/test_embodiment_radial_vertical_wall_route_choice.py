import json
import pytest
from projects.manipulator import embodiment_radial_vertical_wall_route_choice as study


def test_observed_clocks_gate_and_failures():
    r = study.audit(8.75)
    assert r["eligible_wall_mm"] == ["4.0"]
    thin, thick = (r["candidates"][w] for w in ("3.5","4.0"))
    assert [x["status"] for x in thin["rows"]]==["passed","passed","failed","blocked","blocked","blocked"]
    assert thin["successful_completion_s"] is None and thin["observed_until_s"]==4.
    assert thin["rows"][2]["peak_stress_pa"] == pytest.approx(100000.7285996681)
    assert thin["rows"][2]["checks"]["stress_pa"] is False
    assert all(row["trace_sha256"] is None and row["peak_stress_pa"] is None for row in thin["rows"][3:])
    assert thick["successful_completion_s"]==8.75 and all(row["status"]=="passed" for row in thick["rows"])
    assert [x["same_joint_reference"] for x in r["pairing"]]==[True,False,False,None,None,None]
    assert [x["same_command"] for x in r["pairing"]]==[True,True,True,None,None,None]
    assert study.audit(1.4)["eligible_wall_mm"]==[]
    assert study.audit()["candidates"]["4.0"]["decision"]=="deadline_unassessed"


def test_missing_and_modified_evidence_rejected():
    first = json.loads(study.entry.SOURCE.with_name("embodiment-radial-vertical-placement-two-v1.json").read_bytes())
    run = first["result"]["run"]
    leg = (first,run,[40])
    with pytest.raises(ValueError,match="Incomplete"):
        study.summarize([leg],first["prescribed_start"],[first["goal_m"],first["successors"][0]["goal_m"]],[],8.75)
    run["trace"][0]["qd_rad_s"][0] += 1e-8
    with pytest.raises(ValueError,match="mismatch"):
        study.summarize([leg],first["prescribed_start"],[first["goal_m"]],[],8.75)


def test_modified_source_bytes_rejected(tmp_path,monkeypatch):
    source = study.entry.SOURCE
    path = tmp_path/"fake.json"
    monkeypatch.setattr(study.entry,"SOURCE",path)
    name = "embodiment-radial-vertical-placement-two-v1.json"
    path.with_name(name).write_bytes(source.with_name(name).read_bytes()+b" ")
    with pytest.raises(ValueError,match="digest mismatch"):
        study.audit(8.75)
