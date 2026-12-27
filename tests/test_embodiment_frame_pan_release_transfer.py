import pytest
from projects.manipulator import embodiment_frame_pan_release_transfer as study


def test_reused_goal_allows_new_request_but_rejects_repeated_displacement():
    goal=[.4,.2,.1]
    old=[.4,.1,.1]
    bank=([[0.,0.,0.]],[])
    train=[dict(goal_m=[0.,0.,0.],delta_m=[0.,0.,0.])]
    assert study.admission(goal,[.3,.2,.1],bank,train,old)["admitted"]
    assert not study.admission(goal,old,bank,train,old)["admitted"]


def test_selection_tamper_refused_before_inference(monkeypatch):
    pinned=study.io.pinned
    def altered(source):
        doc=pinned(source)
        if source==study.CHOICE:
            for d in doc["decisions"]:
                d["selected"]=None
        return doc
    monkeypatch.setattr(study.io,"pinned",altered)
    with pytest.raises(ValueError,match="selection"):
        study.report()


def test_failed_admission_blocks_both_policies(monkeypatch):
    monkeypatch.setattr(study,"admission",lambda *args:dict(admitted=False))
    def forbidden(*args):
        raise AssertionError("Excluded requests cannot issue commands")
    monkeypatch.setattr(study.pan.prior.curriculum.adapter,"predict",forbidden)
    doc=study.report()
    assert doc["run"] is None and doc["checks"] is None
    assert doc["registration"]["start_sha256"]!=doc["registration"]["old_start_sha256"]
    assert all(v["status"]=="geometry_excluded" for v in doc["decisions"].values())
