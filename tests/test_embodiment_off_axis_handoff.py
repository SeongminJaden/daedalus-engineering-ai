import json
import numpy as np
import pytest
from projects.manipulator import embodiment_off_axis_handoff as study


def test_label_lineage_and_strict_support_growth():
    training=study.axis.learned.adapter.training()
    model,new,records=study.fit(training)
    assert len(new)==12 and len(records)==72
    teacher=study.source.radial.bc.teacher()
    assert model["teacher_sha256"]==teacher["content_sha256"]
    for r in new:
        delta=np.array(r["delta_mm"])/1000
        np.testing.assert_allclose(r["label_m"],teacher["gain"]*delta,atol=1e-14)
        assert r["parent_margin_m"]>model["boundary_guard_m"]
        issued=study.axis.learned.infer({"command_m":None},model,r["tool_xyz"],r["goal_m"])
        assert issued["status"]=="issued"
    assert study.axis.learned.infer({"command_m":None},model,[0.,0.,0.],[.2,.2,.2])["command_m"] is None
    with pytest.raises(ValueError):
        study.fit(dict(training,split="held_out"))


def test_split_and_preserved_baseline():
    d=json.loads(study.ARCHIVE.read_text())
    assert d["goals"]==[[.4391,.1906,.0247],[.4596,.1713,.0264]]
    _,_,records=study.fit(study.axis.learned.adapter.training())
    for c in d["cases"].values():
        before,after=c["policies"]["frozen"],c["policies"]["off_axis"]
        assert before[0]["start"]==after[0]["start"]
        for rows in (before,after):
            for r in rows:
                if r["outcome"] is None:
                    assert r["status"]=="blocked"
                    continue
                o=r["outcome"]
                study.axis.learned.verify_disjoint(records,r["goal_m"],o["request"]["tool_xyz"])
                if o["decision"]["command_m"] is None:
                    assert o["run"] is o["ik"] is None
            if rows[0]["status"]=="passed":
                assert rows[1]["start"]==study.previous.prior.handoff(dict(rows[0]["outcome"],start=rows[0]["start"]))


def test_archive_regeneration():
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
