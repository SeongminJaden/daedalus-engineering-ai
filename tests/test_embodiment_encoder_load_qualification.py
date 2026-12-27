import pytest
from projects.manipulator import embodiment_encoder_load_qualification as q


def test_static_and_motion_horizons():
    r=q.report()
    empty,motion,all_loads,service,missing=r["decisions"]
    assert [d["status"] for d in r["decisions"]]==["selected","insufficient_evidence","no_feasible_option","no_feasible_option","insufficient_evidence"]
    candidate,= [c for c in r["dataset"]["candidates"] if c["id"]==empty["selected"]]
    assert (candidate["design"],candidate["policy"])==("short","radial")
    evidence,= [c for c in all_loads["candidates"] if c["candidate_id"]==candidate["id"]]
    assert evidence["failed"][0]==dict(load_g=100,gates=["stress"])
    assert all(o["motion_outcome"] is None and o["trace_sha256"] is None for o in r["dataset"]["observations"])
    assert motion["selected"] is service["selected"] is missing["selected"] is None


def test_missing_sample_stays_unknown():
    data=q.export()
    data["observations"]=[o for o in data["observations"] if o["load_g"]!=0]
    assert all(c["status"]=="unknown" for c in q.decide(data,[0],"static")["candidates"])
    with pytest.raises(ValueError):
        q.decide(data,[0,0],"static")


def test_partial_gate_record_cannot_pass():
    data=q.export()
    for o in data["observations"]:
        o["static_checks"]={}
    assert q.decide(data,[0],"static")["status"]=="insufficient_evidence"
