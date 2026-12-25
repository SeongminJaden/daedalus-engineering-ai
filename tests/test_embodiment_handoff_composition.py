import json
import numpy as np
import pytest
from projects.manipulator import embodiment_handoff_composition as study


def test_midpoint_certificate_and_training_only():
    train=study.axis.learned.adapter.training()
    model,added,records=study.fit(train)
    assert len(records)==72 and len(added)==12
    parents={study.source.digest(r):r for r in records[:-12]}
    assert len({tuple(r["delta_mm"]) for r in records})==72
    for r in added:
        vertices=[parents[k]["delta_mm"] for k in r["midpoint_vertex_sha256"]]
        np.testing.assert_array_equal(np.mean(vertices,axis=0),r["delta_mm"])
        labels=[parents[k]["label_m"] for k in r["source_record_sha256"]]
        np.testing.assert_allclose(np.sum(labels,axis=0),r["label_m"],atol=1e-14)
    with pytest.raises(ValueError):
        study.fit(dict(train,split="evaluation"))


def test_disjoint_targets_and_preserved_support():
    train=study.axis.learned.adapter.training()
    old,_,_=study.axis.fit(train)
    model,_,records=study.fit(train)
    np.testing.assert_allclose(model["matrix"],old["matrix"],rtol=0,atol=1e-14)
    empty=dict(command_m=None)
    for p in ([.016,.016,0.],[.025,.023,.017],[0.,0.,0.]):
        assert study.axis.learned.infer(empty,model,[0.,0.,0.],p)["status"]==study.axis.learned.infer(empty,old,[0.,0.,0.],p)["status"]
    bad=records[-1]
    with pytest.raises(ValueError,match="overlap"):
        study.axis.learned.verify_disjoint(records,bad["goal_m"],train["rows"][0]["tool_xyz"])


def test_reproduce_and_matched_execution():
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for c in d["cases"].values():
        before,after=(c["policies"][p] for p in ("frozen","composed"))
        assert len(before)==len(after)==2
        for b,a in zip(before,after):
            assert b["start"]==a["start"] and b["status"]==a["status"]
            if b["outcome"]:
                assert b["outcome"]["decision"]["command_m"]==a["outcome"]["decision"]["command_m"]
            if b["status"]=="abstained":
                assert b["outcome"]["run"] is a["outcome"]["run"] is None
