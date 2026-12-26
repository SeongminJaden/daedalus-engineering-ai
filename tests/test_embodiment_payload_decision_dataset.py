import copy

import pytest

from projects.manipulator import embodiment_payload_decision_dataset as ds


def test_regeneration_and_execution_grouping():
    d=ds.export()
    assert ds.encoded(d).encode()==ds.ARCHIVE.read_bytes()
    assert ds.validate(d)==dict(contexts=6,groups=8,marks=18,executed=18)
    ids=[k for g in d["groups"].values() for k in g["mark_ids"]]
    assert len(ids)==len(set(ids))==18
    for context in d["contexts"].values():
        observed=[k for split in context["assessments"].values() for gauge in split.values() for k in gauge["per_group"]]
        assert set(observed)==set(d["groups"]) and len(observed)==8


def test_split_reader_missing_evidence_and_margins():
    develop,target=(ds.read(ds.ARCHIVE,s) for s in ds.SPLITS)
    assert len(develop["marks"])==12 and len(target["marks"])==6
    assert not set(develop["marks"]) & set(target["marks"])
    assert all(g["task_id"]==develop["protocol"]["task_id"] for g in develop["groups"].values())
    ctx=target["contexts"]["stress_reserve"]
    assert ctx["frozen_wall"]=="4.0"
    assert ctx["assessments"]["4.0"]["required_two_loads"]["status"]=="unassessed"
    for k,g in target["groups"].items():
        if g["payload_g"]==150:
            assert not g["mark_ids"] and g["release_sha256"] is None
            assert ctx["assessments"][g["wall_mm"]]["per_group"][k]["margins"]["stress_pa"] is None
    assert develop["contexts"]["stress_reserve"]["assessments"]["3.5"]["required_two_loads"]["margins"]["stress_pa"]<0
    assert target["contexts"]["mass_plus_stress"]["frozen_wall"] is None


def test_refuse_tampering_and_leakage():
    data=ds.export()
    other=copy.deepcopy(data)
    other["groups"][next(iter(other["groups"]))]["split"]="transfer_evaluation"
    with pytest.raises(ValueError,match="leakage"):
        ds.validate(other)
    data["contexts"]["stress_reserve"]["frozen_wall"]="3.5"
    with pytest.raises(ValueError,match="pinned"):
        ds.validate(data)
    with pytest.raises(ValueError,match="Expected"):
        ds.read(ds.ARCHIVE,"training")
