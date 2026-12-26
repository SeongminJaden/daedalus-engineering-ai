import json

import pytest

from projects.manipulator import embodiment_triangular_paired_dataset as ds


def test_canonical_export_and_reader():
    data=ds.export()
    assert ds.encoded(data).encode()==ds.ARCHIVE.read_bytes()
    assert ds.validate(data)==dict(rows=12,pairs=6,executions=12)
    for split in ("development","evaluation"):
        rows=ds.read_design_inputs(ds.ARCHIVE,split)
        assert len(rows)==6
        assert all(r["split"]==split for r in rows)
        assert {r["wall_mm"] for r in rows}=={"3.5","4.0"}
        assert len({r["task_id"] for r in rows})==1
        for pair in {r["pair_id"] for r in rows}:
            assert sum(r["pair_id"]==pair for r in rows)==2
        for r in rows:
            src=ds.choice.load(r["source"])
            for key in r["run_pointer"][1:].split("/"):
                src=src[int(key)] if isinstance(src,list) else src[key]
            assert ds.choice.digest(src["trace"])==r["outcome"]["trace_sha256"]


def test_reject_mutations():
    data=ds.export()
    data["rows"][0]["split"]="evaluation" if data["rows"][0]["split"]=="development" else "development"
    with pytest.raises(ValueError,match="leakage"):
        ds.validate(data)
    data=ds.export()
    data["rows"][0]["policy_decision"]["command_m"][0]+=.00001
    with pytest.raises(ValueError,match="pinned"):
        ds.validate(data)
    with pytest.raises(ValueError,match="development or evaluation"):
        ds.read_design_inputs(ds.ARCHIVE,"training")


def test_censored_and_failure_labels():
    row=dict(goal_m=[0,0,0],status="abstained",trace_sha256=None,metrics=None,gates=None)
    assert ds.pack_outcome(row,None)["final_state_sha256"] is None
    with pytest.raises(ValueError,match="fabricated"):
        ds.pack_outcome(dict(row,status="passed"),None)
    with pytest.raises(ValueError,match="has a trace"):
        ds.pack_outcome(dict(row,trace_sha256="fake"),None)
    data=ds.export()
    data["rows"][0]["outcome"]["status"]="failed"
    with pytest.raises(ValueError,match="pinned"):
        ds.validate(data)
