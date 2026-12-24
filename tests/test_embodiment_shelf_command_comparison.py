import json
import pytest
from projects.manipulator import embodiment_shelf_command_comparison as study


def test_exact_regeneration_and_disjoint_counts():
    r=study.audit()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert len(r["comparisons"])==4 and len(r["evidence"])==4
    assert r["distinct_executed_legs"]==7
    for c in r["comparisons"]:
        if c["design"]=="short":
            assert c["frozen_rows"]=="short_control" and c["authored_rows"]=="short_authored"
            for d,f,a in zip(c["frozen_minus_authored"],r["evidence"]["short_control"],r["evidence"]["short_authored"]):
                assert d["task_error_m"]==f["metrics"]["task_error_m"]-a["metrics"]["task_error_m"]
        else:
            assert c["authored_rows"] is None and c["frozen_minus_authored"]==[None]*3
    assert [x["source_status"] for x in r["evidence"]["nominal_joint_start"]]==["abstained","blocked_by_predecessor","blocked_by_predecessor"]
    assert [x["source_status"] for x in r["evidence"]["nominal_tcp_start"]]==["failed","blocked_by_predecessor","blocked_by_predecessor"]


@pytest.mark.parametrize("fault",["duplicate","clock","reset"])
def test_refuse_incompatible_evidence(monkeypatch,fault):
    original=study.pin
    def altered(path,sha):
        doc=original(path,sha)
        if path==study.decision.ARCHIVE and fault=="duplicate":
            rows=doc["outcomes"]["short_control"]["rows"]
            rows[1]["trace_sha256"]=rows[0]["trace_sha256"]
        if path==study.second.ARCHIVE and fault=="clock":
            doc["absolute_deadlines_s"][-1]=6.
        if path==study.third.ARCHIVE and fault=="reset":
            doc["start"]["qd_rad_s"]=[0.]*6
        return doc
    monkeypatch.setattr(study,"pin",altered)
    with pytest.raises(ValueError):
        study.audit()
